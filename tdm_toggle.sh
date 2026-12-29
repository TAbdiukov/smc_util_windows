#!/bin/bash

cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1

if [[ -f "tdm_started" ]]; then
  echo "Switching off TDM"
  exec ./tdm_off.sh
else
  echo "Switch on TDM"
  exec ./tdm_on.sh
fi
