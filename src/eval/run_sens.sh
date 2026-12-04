#!/bin/sh
# Resumable runner for the post-hoc sensitivity analyses (src/eval/sensitivity.py), one job at a time (3.7 GB RAM).
# Usage, from Paper6/: sh src/eval/run_sens.sh >> results/sens/run.log 2>&1
OUT=results/sens
SITES="BMS UNLV UOSMRL ULL UAT NELHA"
OTHER="indoor:pos06 indoor:pos13 indoor:pos14 indoor:pos16 indoor:pos17 indoor:pos18 thermal:TP004_env1 thermal:TP007_env1 thermal:TP007_env2 thermal:TP010_env1"
job() {  # job OUTPUT ARGS...
  f=$1; shift
  if [ -f "$f" ]; then return; fi
  echo "$(date '+%F %T') start $*"
  python -I -W ignore src/eval/sensitivity.py "$@" || echo "$(date '+%F %T') FAILED $*"
}
for v in base; do
  for s in $SITES; do job $OUT/node_$v/$s.json node $v $s; done
  for o in $OTHER; do k=${o%%:*}; n=${o#*:}; job $OUT/node_$v/other/${k}_$n.json node $v $k $n; done
done
for s in $SITES; do job $OUT/year2023/$s.json year2023 $s; done
for v in combined conv1 conv5 sleep01 sleep1 eta06 eta095; do
  for s in $SITES; do job $OUT/node_$v/$s.json node $v $s; done
  for o in $OTHER; do k=${o%%:*}; n=${o#*:}; job $OUT/node_$v/other/${k}_$n.json node $v $k $n; done
done
for s in $SITES; do job $OUT/fine/$s.json fine $s; done
for o in $OTHER; do k=${o%%:*}; n=${o#*:}; job $OUT/fine/${k}_$n.json fine $k $n; done
for m in 60 15; do for s in $SITES; do job $OUT/slots$m/$s.json slots $m $s; done; done
echo "$(date '+%F %T') ALL DONE"
