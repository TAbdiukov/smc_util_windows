# 1.2

- Builds the Windows SMC utility for x64 and x86 with InpOut and adds a manual
  Windows TDM toggle. The separate `tdm_on.bat` and `tdm_off.bat` scripts remain
  available. The InpOut archive is identical to the one attached to 1.1.
- Adds Linux iMac power-button integration from Freek Mank
  ([upstream PR #11](https://github.com/floe/smc_util/pull/11)). One press toggles
  TDM and a second press within one second shuts down.
- Makes `SmcDumpKey` return an error on a failed write, keeps the TDM marker and
  display action unchanged when a write fails, scopes TDM state to the current
  boot, and makes the Windows delays work with redirected input.
- Adds CI builds and mock tests for Linux and both Windows architectures.

## Known limitations

- Tested against a mock SMC only, not on real hardware.
- Physical iMac power-button integration is Linux-only. The Linux display step
  requires an accessible X session and the correct `xrandr` output.
- Some users report that TDM exit fails or leaves a blank screen on their iMac.
  The exit `MVMR` value remains `02`.
  See the [reports on PR #11](https://github.com/floe/smc_util/pull/11#issuecomment-3516347981).
