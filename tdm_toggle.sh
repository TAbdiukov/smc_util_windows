#!/bin/bash
set -e

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

state_dir=${SMC_TDM_STATE_DIR:-/run/smc_util}
umask 077
mkdir -p -- "$state_dir"
exec 9>"$state_dir/tdm.lock"
flock 9

marker=$state_dir/tdm_started
mode=${1:-toggle}
if [[ $mode == toggle ]]; then
  if [[ -f $marker ]]; then
    mode=off
  else
    mode=on
  fi
fi

case $mode in
  on)  mvhr=1; display_action=--off ;;
  off) mvhr=0; display_action=--auto ;;
  *) echo "Usage: $0 [on|off]" >&2; exit 2 ;;
esac

./SmcDumpKey MVHR "$mvhr"
sleep 1
./SmcDumpKey MVMR 2
sleep 2

if [[ $mode == on ]]; then
  touch -- "$marker"
else
  rm -f -- "$marker"
fi
DISPLAY=${DISPLAY:-:0.0} xrandr --output "${SMC_TDM_OUTPUT:-eDP}" "$display_action"
