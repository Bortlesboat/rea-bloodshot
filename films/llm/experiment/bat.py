"""Reproduce the two prompts with SmolLM2-360M on CPU. No sampling, no remote model code.

Use 'uv run --script bat.py' or supply a local snapshot as the first argument.
"""
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["torch==2.7.1","transformers==4.55.4","numpy>=1.26,<3"]
# [tool.uv.sources]
# torch = { index = "pytorch-cpu" }
# [[tool.uv.index]]
# name = "pytorch-cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# ///
import json
import sys
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

NAME="HuggingFaceTB/SmolLM2-360M"
REV="f8027fd0eaeea54caa13c31d31b9fdc459c38b49"
path=sys.argv[1] if len(sys.argv)>1 else NAME
torch.set_num_threads(2)
tokenizer=AutoTokenizer.from_pretrained(path, revision=REV, trust_remote_code=False)
model=AutoModelForCausalLM.from_pretrained(path, revision=REV, attn_implementation="eager",
    torch_dtype=torch.float32, trust_remote_code=False, use_safetensors=True).eval()
target,=tokenizer.encode(" flew", add_special_tokens=False)

@torch.inference_mode()
def score(word):
    prompt=f"I walked into the {word} and saw a bat. The bat"
    ids=tokenizer.encode(prompt, return_tensors="pt",add_special_tokens=False)
    state=model(ids,use_cache=False,output_attentions=True,output_hidden_states=True)
    logits=state.logits[0,-1]
    probs=logits.softmax(dim=-1)
    p,idx=probs.topk(8)
    indices=ids[0].tolist()
    hidden=torch.stack([v[0,-1] for v in state.hidden_states])
    # Select one attention head deterministically for the close-up on the
    # place word. This is a single head, not an average or a causal attribution.
    by_head=torch.stack([a[0,:,-1] for a in state.attentions])
    block,head=divmod(by_head[:,:,4].argmax().item(),model.config.num_attention_heads)
    focus=dict(layer=block+1,head=head+1,weights=by_head[block,head].tolist())
    return dict(focus=focus,prompt=prompt,ids=indices,tokens=[tokenizer.decode([i]) for i in indices],
        top8=[dict(token=tokenizer.decode([i]),probability=x) for x,i in zip(p.tolist(),idx.tolist())],
        p_flew=probs[target].item(),rank=1+int((logits>logits[target]).sum()),
        features=hidden[[0,1,4,8,16,24,31,32]].tolist(),
        first12=hidden[:,:12].tolist(),attention_headmean=[a[0,:,-1].mean(dim=0).tolist() for a in state.attentions])

@torch.inference_mode()
def extend(prompt):
    ids=tokenizer.encode(prompt,return_tensors="pt",add_special_tokens=False)
    logits=model(ids,use_cache=False).logits[0,-1]
    probs=logits.softmax(dim=-1)
    def item(i):
        return dict(token=tokenizer.decode([i]),score=logits[i].item(),probability=probs[i].item(),
                    rank=1+(logits>logits[i]).sum().item())
    extra=[tokenizer.encode(t,add_special_tokens=False)[0] for t in (" cold"," hot"," and"," away",".")]
    return dict(prompt=prompt,top=[item(i) for i in probs.topk(6).indices.tolist()],examples=[item(i) for i in extra])

if __name__=="__main__":
    a,b=(score(x) for x in ("stadium","cave"))
    assert a["first12"][0]==b["first12"][0] and a["first12"][-1]!=b["first12"][-1]
    assert a["top8"][0]["token"]==b["top8"][0]["token"]==" was"
    example={x:[tokenizer.decode([i]) for i in tokenizer.encode(x,add_special_tokens=False)]
             for x in (' bat',' batting','.', ' flew',' was',' was a',' in the',' rainy day')}
    print(json.dumps(dict(additional=[extend(s) for s in ("Ice is","Ice is cold","The sky is","The sky is blue","Fire is","Ice is a","Ice is a solid")],example=example,model=NAME,revision=REV, vocabulary=model.config.vocab_size,
        width=model.config.hidden_size, layers=model.config.num_hidden_layers,
        heads=model.config.num_attention_heads, target_id=target, temperature=1, stadium=a, cave=b,
        multiple=b["p_flew"]/a["p_flew"]),indent=2))
