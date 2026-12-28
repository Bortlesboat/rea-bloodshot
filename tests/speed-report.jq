# jq -s -f tests/speed-report.jq RESULTS.jsonl
# Compare only cases that completed on every run. A wrong cut list remains
# visible even if all processes exited successfully.
def median:
  sort as $ordered | (length / 2 | floor) as $m
  | if length % 2 == 1 then $ordered[$m] else ($ordered[$m - 1] + $ordered[$m]) / 2 end;

def cuts:
  type == "array" and . == unique and all(.[]; type == "number" and . == floor and . > 0);

def valid:
  (.id | type == "string" and length > 0) and
  (.sha256 | type == "string" and test("^[a-f0-9]{64}$")) and
  (.expected | cuts) and (.trial | type == "number" and . == floor and . >= 1 and . <= 99) and
  (.exit | type == "number" and . == floor and . >= 0) and
  (if .exit == 0 then (.found | cuts) else .found == null end) and
  ([.seconds,.cpu,.peak_kb,.stored_bytes] | all(.[]; type == "number" and . >= 0)) and
  .correct == (.exit == 0 and .found == .expected);

# Check newly recorded orders. Older runs did not record execution position.
def balanced($runs):
  (group_by(.trial) | map(sort_by(.position))) as $orders
  | all($orders[]; map(.position) == [1,2,3]) and
    ($runs % 3 != 0 or
     (group_by([.method,.position]) | length == 9 and all(.[]; length == $runs / 3))) and
    ($runs % 6 != 0 or
     ($orders | group_by(map(.method)) | length == 6 and all(.[]; length == $runs / 6)));

def summarize($runs):
  if (map(.trial) | sort) != [range(1; $runs+1)] then error("Missing or duplicate trial")
  else
    {
      failures: map(select(.exit != 0)) | length,
      exact_cuts: all(.[]; .correct),
      median_seconds: (if all(.[]; .exit == 0) then (map(.seconds) | median) else null end),
      median_bytes: (if all(.[]; .exit == 0) then (map(.stored_bytes) | median) else null end)
    }
  end;

def totals($key):
  map(select(.[$key].median_seconds != null and .ref.median_seconds != null))
  | {
      paired:length,
      faster:map(select(.[$key].median_seconds < .ref.median_seconds)) | length,
      exact_both:map(select(.[$key].exact_cuts and .ref.exact_cuts)) | length,
      faster_when_both_exact:map(select(.[$key].exact_cuts and .ref.exact_cuts and
                                         .[$key].median_seconds < .ref.median_seconds)) | length
    };

if length == 0 then error("No measurements")
elif any(.[]; valid | not) then error("Invalid input digest, cut list, timing or verdict")
else . end
| any(.[]; has("position")) as $positions
| (map(.trial) | max) as $runs
| group_by(.id)
| map(
    if (map(.sha256) | unique | length) != 1 or (map(.expected) | unique | length) != 1 or
       (map(.method) | unique) != ["blood", "ref", "survey"] then
        error("Cannot compare different inputs, labels or methods for \(.[0].id)")
    elif $positions and (balanced($runs) | not) then error("Unbalanced trial order for \(.[0].id)")
    else
        {id:.[0].id} + (group_by(.method) | map({key:.[0].method,value:summarize($runs)}) | from_entries)
    end
  )
| {trials:$runs, reconstruction:totals("blood"), survey:totals("survey"), cases:.}
