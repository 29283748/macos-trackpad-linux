# macOS trackpad acceleration on Debian and Arch Linux

This prototype uses the one-finger pointer curve captured from a built-in macOS trackpad at acceleration index 0.6875. The Python reference and the libinput patch take physical motion, convert it to 400-counts-per-inch units, and apply the 120 Hz timing adjustment. The model assumes zero quartic gain. A comparison against recorded macOS cursor events is still pending.

Run the reference-model tests with `python3 -m unittest discover -s tests -v`. GitHub Actions runs the same tests on pushes and pull requests; these tests characterize the Python model, not its parity with the libinput patch or macOS hardware.

## Permanent installation for GNOME Wayland

Choose your distribution below, then follow **Activate and verify**. Start in a checkout of this repository. The patch targets libinput 1.31.3. Debian GNOME 51 was verified on an HP EliteBook 840 G7. The Arch commands follow the official x86_64 packaging recipe and still need a live-session test.

### Debian

These commands target Debian package version `1.31.3-1`. Enable matching Debian source repositories (`deb-src`) for `apt source` and `apt build-dep`. If you already built the patched Debian package, skip to the extraction block.

```sh
(
    set -e
    test "$(dpkg-query -W -f='${Version}' libinput10)" = 1.31.3-1 || { echo "Check the patch against your installed libinput version first"; exit 1; }
    sudo apt install build-essential dpkg-dev
    sudo apt build-dep libinput
    patch_file="$PWD/libinput-1.31.3.patch"
    mkdir -p debian-build
    cd debian-build
    apt source libinput=1.31.3-1
    cd libinput-1.31.3
    patch -p1 < "$patch_file"
    dpkg-buildpackage -b -us -uc
)
```

From the repository root, extract the package and record the private library path for activation.

```sh
(
    set -e
    dest="$HOME/.local/lib/trackpad-acceleration/1.31.3-1"
    mkdir -p "$dest"
    dpkg-deb -x "debian-build/libinput10_1.31.3-1_$(dpkg --print-architecture).deb" "$dest"
    lib="$dest/usr/lib/$(dpkg-architecture -qDEB_HOST_MULTIARCH)/libinput.so.10"
    test -r "$lib"
    printf '%s\n' "$lib" > "$dest/../library-path"
)
```

### Arch Linux

Use the Arch packaging revision matching `pacman -Q libinput`. The commands below target `1.31.3-1` with standard makepkg build and output directories. If Arch has moved to a newer upstream release, port the patch to that release before enabling it. Run makepkg as your regular user. [Arch libinput PKGBUILD](https://gitlab.archlinux.org/archlinux/packaging/packages/libinput/-/blob/1.31.3-1/PKGBUILD)

```sh
(
    set -e
    test "$(pacman -Q libinput)" = 'libinput 1.31.3-1' || { echo "Check the patch against your installed libinput version first"; exit 1; }
    sudo pacman -S --needed base-devel git
    patch_file="$PWD/libinput-1.31.3.patch"
    git clone --depth 1 --branch 1.31.3-1 https://gitlab.archlinux.org/archlinux/packaging/packages/libinput.git arch-build
    cd arch-build
    makepkg --syncdeps --nobuild
    patch -d src/libinput -p1 < "$patch_file"
    makepkg --noextract
    pkg=$(makepkg --packagelist | grep '/libinput-1\.31\.3-1-x86_64\.pkg\.tar\.' | head -1)
    test -f "$pkg"
    dest="$HOME/.local/lib/trackpad-acceleration/1.31.3-1"
    mkdir -p "$dest"
    bsdtar -xf "$pkg" -C "$dest" usr/lib/libinput.so.10 'usr/lib/libinput.so.10.*'
    lib="$dest/usr/lib/libinput.so.10"
    test -r "$lib"
    printf '%s\n' "$lib" > "$dest/../library-path"
)
```

If makepkg reports a missing signer key, import the fingerprint listed in the linked PKGBUILD into your user keyring, then retry from the failed makepkg step.

### Activate and verify

Run this in your GNOME Wayland session. The first command should show a running GNOME Shell service. The loop lists the exact device names available for the filter.

```sh
systemctl --user list-units --type=service --state=running --no-legend 'org.gnome.Shell@*.service'
for event_dir in /sys/class/input/event*; do
    if udevadm info -q property -p "$event_dir" | grep -qx 'ID_INPUT_TOUCHPAD=1'; then
        printf '/dev/input/%s  %s\n' "${event_dir##*/}" "$(cat "$event_dir/device/name")"
    fi
done
```

Choose the touchpad event node below. The exact device name persists across boots even if the kernel assigns a different event number.

```sh
(
    set -e
    node=/dev/input/event7  # Replace with your touchpad node
    event_dir="/sys/class/input/${node##*/}"
    udevadm info -q property -p "$event_dir" | grep -qx 'ID_INPUT_TOUCHPAD=1'
    name=$(cat "$event_dir/device/name")
    lib=$(cat "$HOME/.local/lib/trackpad-acceleration/library-path")
    test -r "$lib"
    systemctl --user list-units --type=service --state=running --no-legend 'org.gnome.Shell@*.service' | grep -q .
    unit_dir="$HOME/.config/systemd/user/org.gnome.Shell@.service.d"
    mkdir -p "$unit_dir"
    printf '[Service]\nEnvironment="LD_PRELOAD=%s"\nEnvironment="MACOS_TRACKPAD_NAME=%s"\n' \
        "$lib" "$name" > "$unit_dir/80-trackpad-acceleration.conf"
    systemctl --user daemon-reload
    if gsettings list-keys org.gnome.desktop.peripherals.touchpad | grep -qx accel-profile; then
        gsettings set org.gnome.desktop.peripherals.touchpad accel-profile adaptive
    fi
    echo "Ready for next login"
)
```

After the confirmation, save your work, log out, and log back in. Check the running compositor directly. A mapping under your private library directory confirms that GNOME loaded the patched library.

```sh
shell_pid=$(pgrep -u "$(id -u)" -x -n gnome-shell) &&
    grep -m1 -F '/trackpad-acceleration/' "/proc/$shell_pid/maps"
```

### Rollback and upgrades

Remove the override and log out and back in to use the distribution library again. If graphical login fails, sign in at a text console with Ctrl+Alt+F3 and run the same commands.

```sh
rm -f "$HOME/.config/systemd/user/org.gnome.Shell@.service.d/80-trackpad-acceleration.conf"
systemctl --user daemon-reload
```

The override pins the compositor to the private build. When your distribution upgrades libinput, rebuild against the new version or remove the override.

## Build a standalone preview

In a checkout of this repository, run the following on Debian. The build directory contains its own libinput and debug-events executable. GNOME continues using the system library during this test.

```sh
sudo apt install build-essential meson ninja-build pkg-config libudev-dev libevdev-dev curl
curl -fLO https://deb.debian.org/debian/pool/main/libi/libinput/libinput_1.31.3.orig.tar.gz
echo '1c37348cf34cc1ac85c94f41a978ec6a81613f7146bf994c9457137c4a85a249  libinput_1.31.3.orig.tar.gz' | sha256sum -c - &&
  mkdir -p libinput-src &&
  tar -xzf libinput_1.31.3.orig.tar.gz --strip-components=1 -C libinput-src &&
  patch -d libinput-src -p1 < libinput-1.31.3.patch &&
  meson setup build libinput-src -Dtests=false -Ddebug-gui=false -Dmtdev=false -Dlibwacom=false -Dlua-plugins=disabled &&
  meson compile -C build libinput-debug-events
```

List touchpads using the udev classification.

```sh
for event_dir in /sys/class/input/event*; do
    if udevadm info -q property -p "$event_dir" | grep -qx 'ID_INPUT_TOUCHPAD=1'; then
        printf '/dev/input/%s  %s\n' "${event_dir##*/}" "$(cat "$event_dir/device/name")"
    fi
done
```

Set `node` to the internal touchpad from that list. Run the command from the checkout. Move one finger slowly and then quickly and look at the POINTER_MOTION rows. End the capture with Ctrl+C. Repeat with MACOS_TRACKPAD_NAME omitted for the stock adaptive curve.

```sh
node=/dev/input/eventX
name=$(cat "/sys/class/input/${node##*/}/device/name")
sudo env MACOS_TRACKPAD_NAME="$name" LIBINPUT_QUIRKS_DIR="$PWD/libinput-src/quirks" \
    ./build/libinput-debug-events --device "$node" --set-profile=adaptive
```

The patch opts in by exact device name and adaptive profile. It uses each axis's units per millimetre and the event timestamp at the point where libinput emits touchpad pointer motion. The trace exercises the patched code in its own process. Live GNOME integration requires Mutter to load the patched library with the device name in its environment. This preview is the hardware check before deploying it to the desktop.
