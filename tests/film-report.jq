# jq -f tests/film-report.jq docs/benchmarks/film-cuts.json
# Only exact presentation-frame matches count. Frame zero is the start.
def indices($frames):
  type == "array" and . == unique and
  all(.[]; type == "number" and . == floor and . > 0 and . < $frames);

def valid:
  .frames as $n
  | (.id | type == "string" and length > 0) and
    (.sha256 | type == "string" and test("^[a-f0-9]{64}$")) and
    ($n | type == "number" and . == floor and . > 0) and
    (.development | type == "boolean") and
    ([.expected, .rea, .reference] | all(.[]; indices($n))) and
    ((has("authored") | not) or .authored == .expected) and
    ((has("stage_changes") | not) or (.stage_changes | indices($n)));

def rate($n; $d): if $d == 0 then null else $n / $d end;

def score($key):
  map({id, missed:(.expected - .[$key]), extra:(.[$key] - .expected),
       hits:(.expected - (.expected - .[$key]) | length)}) as $scores
  | ($scores | map(.hits) | add // 0) as $hits
  | ($scores | map(.extra | length) | add // 0) as $extra
  | ($scores | map(.missed | length) | add // 0) as $missed
  | ($scores | map(select(.extra != [] or .missed != []))) as $errors
  | {hits:$hits, extra:$extra, missed:$missed,
     precision:rate($hits; $hits + $extra), recall:rate($hits; $hits + $missed),
     exact_lists:(length - ($errors | length)), errors:$errors};

def summarize:
  {films:length, frames:(map(.frames) | add // 0), cuts:(map(.expected | length) | add // 0),
   rea:score("rea"), reference:score("reference")};

if type != "array" or length == 0 then error("Missing film labels")
elif any(.[]; valid | not) then error("Invalid film, source hash, split or frame list")
elif (map(.id) | unique | length) != length or (map(.sha256) | unique | length) != length
  then error("Repeated film or source")
else
  {all:summarize, development:(map(select(.development)) | summarize),
   additional:(map(select(.development == false)) | summarize),
   stage_changes:(map(select(has("stage_changes")) | .expected = .stage_changes) | summarize)}
end
