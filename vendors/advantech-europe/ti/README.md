# Advantech Texas Instruments BSP overlays

This directory contains **Advantech-specific KAS configuration fragments and machine overrides**
for Texas Instruments based BSPs in this registry.

Use these fragments when you need to:

- Add the Advantech overlay layer on top of the upstream TI Arago BSP (`meta-ti`, `meta-arago`).
- Select Advantech product machines (e.g. ECU-1270) while still using the upstream TI layer set.

If you are looking for the **upstream TI** layer definitions and the TI EVMs, see:

- `vendors/ti/`

## What's included

### KAS fragments (Advantech layers)

- `modular-bsp-ti.yml`
  - Adds the Advantech overlay layer `meta-modular-bsp-ti` from the private GitHub repository
    `https://github.com/Advantech-EECC/meta-modular-bsp-ti.git`, tracking the `scarthgap`
    branch (not pinned to a commit while board support is preliminary).
- `adv-ti-11.01.02.01-scarthgap.yml`
  - Includes `vendors/ti/ti-scarthgap.yml` and `modular-bsp-ti.yml`, and pins `meta-ti` and
    `meta-arago` to the revisions of TI Processor SDK Linux 11.01.02.01.

### Machine overrides

- `machine/ecu1270-2g.yml`
  - Sets `machine: "ecu1270-2g"` for the Advantech ECU-1270-531A (2 GB).

### Test jobs

- `test/jobs/ecu1270-2g-modbsp.yaml`
  - **Draft** LAVA job for the
    [modular BSP test definitions](https://github.com/Advantech-EECC/modular-bsp-test-definitions),
    used by the preset's `direct-ssh` testing backend. Values come from the board devicetree and
    have not been checked on hardware yet; entries marked `TODO(draft)` need confirming on a
    running board (thermal zones, CPU OPPs, eMMC size, Wake-on-LAN, COM port names, RTC and
    watchdog numbering).

## Layer stack

| Layer | Source | Role |
|-------|--------|------|
| `meta-ti` (`meta-ti-bsp`, `meta-ti-extras`) | `https://github.com/TexasInstruments/meta-ti.git` @ `0e2876e2` | TI BSP: `j722s-evm.conf`, `u-boot-ti-staging`, `linux-ti-staging`, k3r5 multiconfig |
| `meta-arago` (`meta-arago-distro`, `meta-arago-extras`) | `https://github.com/TexasInstruments/meta-arago.git` @ `67c473bc` | `arago` distro, `tisdk-*` images |
| `meta-modular-bsp-ti` | `https://github.com/Advantech-EECC/meta-modular-bsp-ti.git` (`scarthgap`, private) | Advantech machine configs, U-Boot and kernel patches, board devicetree |

The overlay declares its own layer collection:

```
BBFILE_COLLECTIONS         += "eecc-ti"
BBFILE_PRIORITY_eecc-ti     = "9"
LAYERDEPENDS_eecc-ti        = "core meta-ti-bsp meta-arago-distro"
LAYERSERIES_COMPAT_eecc-ti  = "scarthgap"
```

`LAYERSERIES_COMPAT` is `scarthgap` only, so the board is offered on scarthgap only.

### Why the SDK pins

The overlay's `u-boot-ti-staging` and `linux-ti-staging` bbappends carry patches and a full board
devicetree. Those were written and reviewed against the components of TI Processor SDK Linux
11.01.02.01 (meta-ti `0e2876e2`, meta-arago `67c473bc`; u-boot-ti-staging `3c06cd621`,
linux-ti-staging `af3896fca`). The generic `vendors/ti/ti-scarthgap.yml` pins newer revisions,
so `adv-ti-11.01.02.01-scarthgap.yml` overrides both commits to keep the patches applying.

The other base layers (`openembedded-core`, `meta-openembedded`, `meta-arm`, ...) come from the
registry's generic scarthgap release fragment and are not pinned to the SDK revisions.

## BSPs in the registry

| Preset | Releases | Device | MACHINE | Machine config |
|--------|----------|--------|---------|----------------|
| `modular-bsp-ecu1270-2g` | scarthgap | `ecu1270-2g` | `ecu1270-2g` | `vendors/advantech-europe/ti/machine/ecu1270-2g.yml` |

The buildable target name is `modular-bsp-ecu1270-2g-scarthgap`. It selects the
`adv-ti-11.01.02.01` vendor release. Support is **preliminary**: nothing has been build- or
boot-tested from the registry yet, so no features are enabled beyond what the `arago` distro
provides. The images are the `tisdk-base-image` and `tisdk-default-image` targets from
`vendors/ti/ti-common.yml`.

The ECU-1270 machine config requires `j722s-evm.conf`. The Cortex-R5 boot loader (tiboot3) is
built by meta-ti's `k3r5` multiconfig as `MACHINE = "ecu1270-2g-k3r5"`, which the overlay also
provides.

## Access to the overlay layer

The overlay is a private GitHub repository. Local builds need GitHub credentials with read access
to `Advantech-EECC/meta-modular-bsp-ti`, for example a `~/.netrc` entry for `github.com` with a
read-only token.

In Azure CI it is fetched with the same `GITHUB_FETCH_TOKEN` netrc as the other private GitHub
layers (see `ci/azure/setup_github_netrc.py`), so the token must have "Contents: read" on this
repository too.

## Build

From the repository root:

```bash
# Fast config checkout/validation (no build)
bsp build modular-bsp-ecu1270-2g-scarthgap --checkout

# Full build
bsp build modular-bsp-ecu1270-2g-scarthgap

# Enter an interactive build shell
bsp shell modular-bsp-ecu1270-2g-scarthgap

# Run the (draft) QA job against a board reachable over SSH
bsp test modular-bsp-ecu1270-2g-scarthgap --ssh-host <board-ip>
```

## References

- Overlay layer (private): https://github.com/Advantech-EECC/meta-modular-bsp-ti
- Original vendor layer the overlay is based on: https://github.com/saurontech/meta-ecu-1270
- TI Processor SDK Linux 11.01.02.01 layer pins: `configs/processor-sdk-linux/processor-sdk-linux-11_01_02_01.txt`
  in https://git.ti.com/cgit/arago-project/oe-layersetup
- Upstream TI vendor README: [`vendors/ti/README.md`](../../ti/README.md)
