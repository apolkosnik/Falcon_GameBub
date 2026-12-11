# Dock keyboard and mouse

The stock Game Bub firmware passes only gamepads to a core. The fork of the
[handheld firmware](https://github.com/apolkosnik/gamebub/tree/falcon-v1.1.0)
(branch `falcon-v1.1.0`: the official v1.1.0 with the 3DO and Minimig cores' additions)
writes a USB keyboard's keys and a USB or Bluetooth mouse on the dock (with the
[dock firmware fork](https://github.com/apolkosnik/dock-firmware/tree/usb-mouse)) to the
Minimig core's registers.

The Falcon core takes them at the same registers (`rtl/gamebub/gb_host.sv`: 0x1030 mouse
motion, 0x1034 buttons, 0x1038 key events), so the only change the firmware needs is to
send them to `apolkosnik.Falcon` too:
[0001-dock-keyboard-and-mouse-for-the-Falcon-core.patch](0001-dock-keyboard-and-mouse-for-the-Falcon-core.patch)
(`firmware/lightgun/src/{lib,keyboard,mouse}.rs`). The branch has it as commit
`bd1155a3`; the patch also applies to the beta5-based fork it was first written for
(`f1b9bec4`, branch `minimig-net-beta5`).

The patch adds host tests (`cargo test` in `firmware/lightgun`: the Falcon IDs and their
variants take the keyboard at 0x1038 and the mouse at 0x1030 / 0x1034, nothing else does).
Building the firmware (the esp Rust toolchain: `~/.cargo/bin` first in PATH, so that
`rust-toolchain.toml` picks it):

```
cd gamebub/firmware/lightgun && cargo test
cd ../handheld && . ~/export-esp.sh && cargo build --release --features=rev4
espflash save-image --chip esp32s3 target/xtensa-esp32s3-espidf/release/handheld app.bin
```

(`espflash save-image` from `firmware/handheld`, so that its `espflash.toml` gives the
8 MB / 80 MHz header and the 5 MB partition.) The UF2 is the official one,
[gamebub-rev4_v1.1.0.uf2](https://github.com/elipsitz/gamebub/releases/tag/v1.1.0), with
this program image in place of its own: the system data partition (the built-in cores'
bitstreams) is kept as it is.

```
tools/uf2_swap_app.py gamebub-rev4_v1.1.0.uf2 app.bin $(git -C gamebub rev-parse HEAD) out.uf2
```

Without it the core works with the handheld's buttons alone (the D-pad / sticks as the
joystick and the mouse, and four buttons as keys; see the README).
