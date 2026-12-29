# Use iMac powerbutton to toggle TDM

Since the powerbutton is the only physical button on the iMac, the following instructions allow using the powerbutton to toggle TDM (and to switch off the iMac as well, of course). No more keyboard/mouse are needed and the iMac can be used as an external monitor.

How it works:
- After boot, the first press enables TDM unless the optional startup hook already enabled it
- One press of the power button toggles TDM mode
- Two presses of the power button (within 1 second) switches off the iMac

# Setup

Build `SmcDumpKey` as described in the [main README](../README.md). Install
`acpid`, `xrandr` and `flock` (from `util-linux`), then put the executable and scripts in a root-owned
installation directory. The following commands assume the default `/opt/smc_util`
and run from the checkout.

```sh
sudo install -d -m 0755 /opt/smc_util/acpi
sudo install -m 0755 SmcDumpKey tdm_on.sh tdm_off.sh tdm_toggle.sh /opt/smc_util/
sudo install -m 0755 acpi/powerbutton.sh acpi/rc.local /opt/smc_util/acpi/
sudo install -m 0644 acpi/powerbutton /etc/acpi/events/smc-util-powerbutton
sudo systemctl enable acpid
sudo systemctl restart acpid
```

For a different installation directory, edit the event file's `action` to point
to the installed `acpi/powerbutton.sh`. Set the desktop power-button action to
**Do Nothing** and check for other ACPI handlers that act on the same event. On
systems where systemd-logind handles the button, set `HandlePowerKey=ignore`
in `/etc/systemd/logind.conf.d/90-smc-util.conf` under `[Login]`, then reboot.

To enable TDM on startup, optionally call `/opt/smc_util/acpi/rc.local` from
your existing startup hook after the X display is available and `applesmc` has
been unloaded. Keep the helper in the installation directory.

The scripts keep state in `/run/smc_util`, which is cleared on reboot, and ignore
markers left by older versions in the checkout. `DISPLAY` defaults to `:0.0` and
`SMC_TDM_OUTPUT` defaults to `eDP`. For a different X session or connector, set
those variables in the startup hook and ACPI action as needed. The root-run ACPI
action needs access to the X session (for example, via its `XAUTHORITY` file).

To undo, remove `/etc/acpi/events/smc-util-powerbutton` and restart `acpid`.
Remove any startup hook and logind override you added, then restore the desktop
power-button action.

_Note_: This was tested on a end-2009 27" iMac running Ubuntu 20.10
