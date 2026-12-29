# smc_util
Apple System Management Control (SMC) utility

Forked from original smc_util repository, with a couple of other, slightly modified, SMC-related tools:
* powermetrics.d from https://gist.github.com/beltex/acbbeef815a7be938abf
* SmcDumpKey.c from https://www.contrib.andrew.cmu.edu/~somlo/OSXKVM/

# How to use

Chances are you're here because of my [blog post](https://floe.butterbrot.org/matrix/hacking/tdm/) or [SO question](https://stackoverflow.com/questions/43491594/reverse-engineering-the-target-display-mode-on-an-imac/), and want to use this to turn an old iMac running Linux into a display.

_Note_: This was tested on a mid-2010 27" iMac running Yosemite and Ubuntu 16.04. Any other model/OS combo might behave differently.

_Note_: I don't have the iMac I used for this anymore, so I can't test anything, sorry. That being said, the steps to use this are (on Ubuntu and derivatives):

```
sudo apt-get install build-essential

git clone https://github.com/floe/smc_util.git
cd smc_util

gcc -O2 -o SmcDumpKey SmcDumpKey.c -Wall
sudo rmmod applesmc # remove the SMC kernel driver to avoid conflicts

sudo ./tdm_on.sh # enable target display mode
sudo ./tdm_off.sh # disable target display mode
```

__IMPORTANT__: when you run `tdm_on.sh` and it works on your iMac, then the display will switch over to the DP input and you won't have the console anymore. Make sure you have a remote shell open first, or maybe a keyboard hotkey set up, so you can also run `tdm_off.sh` again to switch back to the internal iMac graphics.

## Linux iMac power button

See the [ACPI setup and removal instructions](acpi/README.md) to toggle TDM with
one press of the iMac power button. A second press within one second shuts down.
The power-button integration comes from Freek Mank's [PR #11](https://github.com/floe/smc_util/pull/11).

## Windows build

The Windows version uses InpOut for direct SMC port I/O. Run it on the Intel Mac
whose SMC you want to access.

Open an **x64 Native Tools Command Prompt for Visual Studio**, change to this
directory, and run:

```
build_windows.bat
```

This creates `smc_util.exe` (x64) and `smc_util_x86.exe` (x86).

### Port-I/O dependency

Download the **InpOut binaries** from
<https://www.highrez.co.uk/downloads/inpout32/> and put `InpOutx64.dll` beside
`smc_util.exe` or `InpOut32.dll` beside `smc_util_x86.exe`. The DLL contains the
corresponding kernel driver and installs/opens it when first loaded; run the
utility from an **Administrator command prompt** for the first run.

InpOut is legacy software and is no longer actively maintained. Its author
reports testing through Windows 10 and says Windows 11 is untested. Windows
security policy may prevent its driver from loading. Review the driver source
and trust the package before installing it: port-I/O drivers grant privileged
hardware access.

### Test

Start with a read-only query:

```
smc_util.exe -k FNum -r
smc_util.exe -k "#KEY" -r
```

The usual `-l`, `-f`, `-k`, `-r`, and `-w` options are supported. Do not try
`tdm_on.bat` or other writes until a read-only query succeeds. Close other SMC
utilities while testing so they do not interfere with SMC transactions.

### Target Display Mode

Run `tdm_on.bat`, `tdm_off.bat`, or `tdm_toggle.bat` from the directory with the
executable and matching InpOut DLL. Each script selects `smc_util.exe` by default.
Pass `x86` to use `smc_util_x86.exe`, for example `tdm_toggle.bat x86`.

Invoking `tdm_toggle.bat` twice within one second requests a Windows shutdown.
The scripts share state for the current boot in `%LOCALAPPDATA%\smc_util`, so use
the same Windows account when switching between them. They also work from a
non-interactive command prompt. Physical iMac power-button support is Linux-only.
Windows documents [system power-button actions](https://learn.microsoft.com/en-us/windows-hardware/customize/power-settings/power-button-and-lid-settings-power-button-action)
and [power-state notifications](https://learn.microsoft.com/en-us/windows/win32/power/wm-powerbroadcast).
Neither establishes a reliable user-mode trigger for the iMac ACPI button with
its default system action disabled.

## Known limitations

- Release 1.2 was tested against a mock SMC only, not on real hardware.
- Users report that TDM exit can leave a blank screen or fail on some iMac
  models and OS configurations. TDM exit still writes `MVMR=02`.
  See the [reports on PR #11](https://github.com/floe/smc_util/pull/11#issuecomment-3516347981).
- The Linux display step uses `xrandr` and needs access to the active X session.
- An `MVMR` write failure leaves the TDM marker and display action unchanged.
  The preceding `MVHR` write may already have reached the SMC.

 _Note_: This was tested on a mid-2010 27" iMac running Yosemite and Ubuntu 16.04. Any other model/OS combo might behave differently.
