# macOS trackpad acceleration on Debian

This prototype uses the one-finger pointer curve captured from a built-in macOS trackpad at acceleration index 0.6875. The Python reference and the libinput patch take physical motion, convert it to 400-counts-per-inch units, and apply the 120 Hz timing adjustment. The model assumes zero quartic gain. A comparison against recorded macOS cursor events is still pending.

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
