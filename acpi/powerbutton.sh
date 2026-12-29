#!/bin/bash
set -e

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

state_dir=${SMC_TDM_STATE_DIR:-/run/smc_util}
umask 077
mkdir -p -- "$state_dir"
previous_press=$state_dir/powerbutton_pressed

exec 9>"$state_dir/powerbutton.lock"
flock 9
# Use boot-relative hundredths of a second so clock corrections cannot affect a pair.
IFS='. ' read -r seconds hundredths _ < /proc/uptime
now=$((10#$seconds * 100 + 10#$hundredths))

if [[ -f $previous_press ]] && read -r previous < "$previous_press" &&
    [[ $previous =~ ^[0-9]{1,12}$ ]] && ((now >= 10#$previous && now - 10#$previous < 100)); then
  rm -f -- "$previous_press"
  exec 9>&-
  exec shutdown now
fi

printf '%s\n' "$now" > "$previous_press"
exec 9>&-
# Let acpid process the second press while the first toggle is still underway.
../tdm_toggle.sh </dev/null &
