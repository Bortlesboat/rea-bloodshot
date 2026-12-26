# Check presentation instants and stream ends independently of rea's JSON.
def clock:
  .streams[0] as $s | .frames as $f |
  ($s.time_base | split("/") | map(tonumber)) as $q |
  ($f[0].best_effort_timestamp) as $first |
  ([$f[] | .best_effort_timestamp - $first]) as $p |
  (if ($s.duration_ts // 0) + ($s.start_pts // $first) - $first > $p[-1] then
    $s.duration_ts + ($s.start_pts // $first) - $first
  else $p[-1] + ($f[-1].duration // $f[-1].pkt_duration // ($p[-1] - $p[-2]))
  end) as $end |
  {num:$q[0], den:$q[1], times:($p+[$end]), primaries:$s.color_primaries, transfer:$s.color_transfer};
(.[0] | clock) as $a |
(.[1] | clock) as $b |
$a.primaries == $b.primaries and $a.transfer == $b.transfer and
($a.times | length) == ($b.times | length) and
all(range(0; ($a.times | length)); . as $i |
  $a.times[$i] * $a.num * $b.den == $b.times[$i] * $b.num * $a.den)
