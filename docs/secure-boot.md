# Secure Boot for Advantech Europe NXP Boards

This document describes how to enable and use the **`secure-boot`** BSP feature for
Advantech Europe NXP-based boards. The feature activates boot-image signing via
NXP's HAB (i.MX8 family) or AHAB (i.MX9 / i.MX95 family) technology.

---

## Table of Contents

- [Overview](#overview)
- [HAB vs AHAB](#hab-vs-ahab)
- [Supported Boards](#supported-boards)
- [Prerequisites](#prerequisites)
  - [Obtaining the NXP Code Signing Tool (CST)](#obtaining-the-nxp-code-signing-tool-cst)
  - [Generating SRK Keys and Certificates](#generating-srk-keys-and-certificates)
- [Environment Variables](#environment-variables)
- [Building a Signed Image](#building-a-signed-image)
- [Fusing / Provisioning the Board](#fusing--provisioning-the-board)
  - [i.MX8 HAB Fusing](#imx8-hab-fusing)
  - [i.MX9 / i.MX95 AHAB Fusing](#imx9--imx95-ahab-fusing)
- [CI / Azure Pipelines](#ci--azure-pipelines)
- [Troubleshooting](#troubleshooting)
- [References](#references)

---

## Overview

Secure boot ensures that only cryptographically signed firmware runs on the SoC,
preventing execution of unauthorised code from the moment the ROM bootstrap loader
runs. The chain of trust covers:

```
ROM (immutable, on-chip)
  └─► SPL / First-stage bootloader  (signed)
        └─► U-Boot / ATF / OP-TEE  (signed)
              └─► Linux kernel       (optionally signed via IMA or UEFI Secure Boot)
```

The `secure-boot` feature activates the `meta-secure-boot` Yocto layer from the
`meta-nxp-security-reference-design` repository, which is already referenced (but
disabled by default) in `vendors/advantech-europe/nxp/modular-bsp-nxp.yml`.

---

## HAB vs AHAB

| **Feature**          | HAB (High Assurance Boot)         | AHAB (Advanced High Assurance Boot) |
|------------------|-----------------------------------|-------------------------------------|
| **SoC family**   | i.MX8M (mx8mm, mx8mp, …)          | i.MX8QM, i.MX8X, i.MX8ULP, i.MX9 (i.MX93, i.MX95) |
| **CST version**  | 3.x (any)                         | 3.4.0 or later                      |
| **Signed images**| SPL, U-Boot, kernel FIT           | Container images (SPL, ATF, U-Boot) |
| **Key type**     | RSA-2048/4096                     | ECDSA-256/384/521 (RSA-2048 is not supported on i.MX8ULP/9) |
| **Layer override** | `hab4`                          | `ahab`                              |
| **BB override**  | `:mx8m-generic-bsp`               | `:mx8x-`, `:mx8qm-`, `:mx8ulp-`, `:mx9-generic-bsp` |

The BSP registry selects the signing scheme and key set automatically via the
`*-generic-bsp` machine overrides injected by `MACHINEOVERRIDES_EXTENDER` in
`meta-freescale`. The same overrides drive the layer's own `hab4` / `ahab` selection.
No manual selection is needed.

---

## Supported Boards

Support is listed at two levels:

* **🅿️ Preset** — a ready-made secure-boot preset is shipped by the registry
* **➕ Composable** — the board supports signing; enable it by adding the `secure-boot` feature to
  the preset's `features:` list in its registry fragment
  (`bsp-registry.advantech-europe.yaml`), or by composing
  `features/secure-boot/secure-boot.yml` with KAS

The releases listed are those for which the board has a preset the `secure-boot` feature can be
added to.

### i.MX8 — HAB

| Board              | Support | Yocto releases                                    |
|--------------------|:-------:|---------------------------------------------------|
| ROM-2620 (ed91)    | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5720 (db5901)  | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5721 (db5901)  | ➕ | scarthgap, styhead, walnascar                     |
| ROM-5721 1G        | ➕ | walnascar, whinlatter, wrynose                    |
| ROM-5721 2G        | 🅿️ | walnascar (preset), whinlatter, wrynose           |
| ROM-5722 (db2510)  | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720           | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720 4G        | ➕ | walnascar, whinlatter, wrynose                    |
| RSB-3720 6G        | ➕ | walnascar, whinlatter, wrynose                    |

### i.MX9 / i.MX95 — AHAB

| Board              | Support | Yocto releases                                    |
|--------------------|:-------:|---------------------------------------------------|
| ROM-2820 (ed93)    | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| AOM-5521 (db2510)  | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |

The only secure-boot preset shipped today is `modular-bsp-rom5721-2g-db5901-secureboot`
(walnascar).

---

## Prerequisites

### Obtaining the NXP Code Signing Tool (CST)

The NXP Code Signing Tool is proprietary software distributed under NXP's licence.

1. Create or log in to a free account on [NXP.com](https://www.nxp.com/).
2. Navigate to **Software & Tools → Security → HAB/AHAB Tools** or search for
   *"i.MX Code Signing Tool"*.
3. Download the latest CST archive (v3.4.0 or later recommended for AHAB support).
4. Extract the archive to a known path (e.g., `/opt/nxp/cst`).
5. Set `CST_TOOL_PATH` to the CST top directory (the one containing `linux64/bin/cst`):
   ```bash
   export CST_TOOL_PATH=/opt/nxp/cst
   ```

> **Licence note:** The CST binary must not be committed to any source repository.
> Store it in a CI secrets vault or a controlled path on your signing host.

### Generating SRK Keys and Certificates

Use the key generation script bundled with CST:

```bash
cd /opt/nxp/cst/keys

# i.MX8 (HAB) — generates RSA-4096 SRK/CSF/IMG keypairs
./hab4_pki_tree.sh \
  -existing-ca n \
  -ca-key-pass-in-env y \
  -use-ecc n \
  -kl 4096 \
  -duration 10 \
  -num-srk 4 \
  -srk-ca y

# i.MX9 / i.MX95 (AHAB) — generates RSA-4096 SRK keypairs
./ahab_pki_tree.sh \
  -existing-ca n \
  -ca-key-pass-in-env y \
  -use-ecc n \
  -kl 4096 \
  -duration 10 \
  -num-srk 4 \
  -srk-ca y
```

After generation, the `crts/` and `keys/` subdirectories contain all certificates
and private keys. Keep private keys **offline** or in an HSM; only the SRK table
(public) is embedded in fuses.

---

## Environment Variables

Secure-boot presets build in the `ubuntu-22.04-csb` environment. It bind-mounts two
host directories into the build container, chosen by these **host** variables:

| Host variable   | Mounted at      | Contents                                                     |
|-----------------|-----------------|--------------------------------------------------------------|
| `CST_TOOL_PATH` | `/opt/cst`      | NXP CST installation (top directory, containing `linux64/bin/cst`) |
| `CST_KEYS_PATH` | `/opt/sig-data` | Signing key store: keys, certificates and `csf_*.cfg` files  |

Both must be set and point to existing directories before `bsp build`. Inside the
container, [`imx-secure-boot.yml`](../vendors/nxp/features/secure-boot/imx-secure-boot.yml)
sets the BitBake variables read by `meta-nxp-security-reference-design`:

| BitBake variable | Value                                  |
|------------------|----------------------------------------|
| `SIG_TOOL_PATH`  | `/opt/cst`                             |
| `SIG_DATA_PATH`  | `/opt/sig-data/hab4` or `/opt/sig-data/ahab`, by SoC |
| `CST_PATH`       | `/opt/cst` (only read by the scarthgap layer branch) |

### Key store layout

`SIG_DATA_PATH` is chosen per signing scheme, matching the layer's own
`hab.bbclass`, so one key store serves every board:

```
$CST_KEYS_PATH/
├── hab4/             # i.MX8M (ROM-5720, ROM-5721, ROM-5722, RSB-3720)
│   ├── csf_hab4.cfg
│   ├── crts/
│   └── keys/
└── ahab/             # i.MX8QM/8X/8ULP/8DXL/9 (ROM-2620, ROM-2820, AOM-5521)
    ├── csf_ahab.cfg
    ├── crts/
    └── keys/
```

If a `csf_*.cfg` is missing, the layer silently falls back to its **sample
configuration**, so always check the signing log for the key paths actually used.

The QA key sets in the internal `yocto-auto` repository (`image/demo/nxp-secure-boot/`)
fit this layout: copy `hab4_rsa2048_sha256` to `hab4/` and
`ahab_ecc256_sha256_no_ca_flag` to `ahab/`. Copy rather than symlink, because
links pointing outside the mount are not visible inside the container. Those keys
are for testing only. Never fuse a production board with them.

> **scarthgap:** the scarthgap branch of the layer reads both the tool and the
> `csf_*.cfg` files from `CST_PATH`. For scarthgap builds, put the key files for
> the target SoC directly inside `$CST_TOOL_PATH`.

---

## Building a Signed Image

### Using the `bsp` CLI

```bash
export CST_TOOL_PATH=/opt/nxp/cst-4.0.1
export CST_KEYS_PATH=/srv/secure-boot/keys

bsp build modular-bsp-rom5721-2g-db5901-secureboot-walnascar
```

To sign another board, add `secure-boot` to its preset's `features:` list and set
`build.environment: "ubuntu-22.04-csb"`, as the ROM-5721 2G preset does.

### Using KAS directly

```bash
kas build <generated-kas-config>.yml
```

The generated KAS configuration already includes the secure-boot feature YAML files
when the feature is activated through the BSP registry. When running KAS outside the
container, set `SIG_TOOL_PATH` and `SIG_DATA_PATH` in `local.conf` yourself.

### Known limitation: signed bootloader not in the disk image

The layer deploys the signed bootloader as `signed-imx-boot-*` next to the image, but
the `.wic` image still carries the **unsigned** `imx-boot`. Until this is fixed in
the layer, write the signed bootloader to the boot medium at the SoC's offset after
flashing, e.g. for i.MX8M:

```bash
sudo dd bs=1k seek=33 if=signed-imx-boot-<machine>-sd.bin-flash_evk of=/dev/mmcblk0 conv=notrunc,fsync
```

---

## Fusing / Provisioning the Board

> ⚠️ **Warning:** Fusing is a one-way, irreversible operation. Writing incorrect
> values will permanently brick the board. Test the signed image on an open board
> before fusing.

### i.MX8 HAB Fusing

1. Boot the signed image on an **open** (un-fused) board and verify HAB events:
   ```
   U-Boot => hab_status
   ```
   Confirm: `Secure boot disabled` with **no HAB events** (no errors).

2. Write the SRK hash fuses using `imx_usb_loader` or U-Boot `fuse` commands:
   ```bash
   # First, obtain the SRK hash words from the NXP srktool utility:
   srktool --hab_ver 4 --certs SRK_1_2_3_4_crt.pem --table SRK_1_2_3_4_table.bin \
           --efuses SRK_1_2_3_4_fuse.bin --digest sha256
   # The output SRK_1_2_3_4_fuse.bin contains 8 x 32-bit words in big-endian order.
   # Convert and program each word (example for i.MX8MP — bank 6, words 0-7;
   # adapt bank/word addresses per your SoC reference manual):
   hexdump -e '"%08X\n"' SRK_1_2_3_4_fuse.bin | \
     awk '{print NR-1, $1}' | \
     while read word val; do
       echo "fuse prog -y 6 $word 0x$val"
     done
   ```
   Run each printed `fuse prog` command in the U-Boot console.

3. Lock the HAB configuration by programming the SEC_CONFIG fuse:
   ```
   fuse prog -y 1 3 0x2000000
   ```
   After reboot, only images signed with matching keys will execute.

### i.MX9 / i.MX95 AHAB Fusing

1. Boot the signed container image on an open board and check AHAB events:
   ```
   U-Boot => ahab_status
   ```
   Confirm: no AHAB events.

2. Program the SRK hash using U-Boot `fuse` commands or `uuu` (Universal Update
   Utility):
   ```
   ahab_close
   ```
   After `ahab_close`, the device enters closed (secure) mode on the next reset.

Refer to NXP application notes **AN4581** (HAB) and **AN12838** (AHAB) for
complete fusing procedures.

---

## CI / Azure Pipelines

Secure-boot builds need the proprietary CST and private signing keys, so they
**must not** run on shared cloud agents. `azure-pipelines.yml` does not build
secure-boot presets yet. A manual-only job on a self-hosted pool, with CST and
keys taken from Azure DevOps secure files, is planned.

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `Code-Signing tool (CST) ... is not installed` | `CST_TOOL_PATH` not set, or not the CST top directory | Point it at the directory containing `linux64/bin/cst` |
| `HAB event: 0x33` in `hab_status` | Image was not signed or signed with the wrong keys | Re-sign the image; check CST output for errors |
| Board hangs after fusing | SRK hash mismatch | Confirm SRK table matches the keys used to sign |
| `AHAB: 0x16` error | AHAB container not signed | Check that `imx-boot-signature` ran and the board was flashed with `signed-imx-boot-*` |
| Signing log shows `.cfg.sample` | No `csf_*.cfg` under `SIG_DATA_PATH` | Check the `$CST_KEYS_PATH/hab4` or `ahab` layout |

---

## References

- [NXP HAB Code Signing Tool User Guide](https://www.nxp.com/docs/en/user-guide/HABCST_UG.pdf)
- [NXP Application Note AN4581 — Secure Boot on i.MX50, i.MX53, and i.MX6 (HAB)](https://www.nxp.com/docs/en/application-note/AN4581.pdf)
- [NXP Application Note AN12838 — AHAB Introduction (i.MX8ULP, i.MX9)](https://www.nxp.com/docs/en/application-note/AN12838.pdf)
- [meta-nxp-security-reference-design (Advantech)](https://github.com/Advantech-EECC/meta-nxp-security-reference-design)
- [NXP i.MX Linux BSP Reference Manual](https://www.nxp.com/docs/en/user-guide/IMX_LINUX_USERS_GUIDE.pdf)
- [Yocto Project Security Guide](https://docs.yoctoproject.org/dev/dev-manual/securing-images.html)
