# Secure Boot and Rootfs Encryption for Advantech Europe NXP Boards

This document describes how to enable and use the **`secure-boot`** and
**`rootfs-encryption`** BSP features for Advantech Europe NXP-based boards.
`secure-boot` signs the boot images for NXP's HAB (i.MX8M) or AHAB (i.MX8QM/8X/8ULP
and i.MX9) boot ROM. `rootfs-encryption` adds per-board encryption of the root
filesystem on top of it.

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
- [Rootfs Encryption](#rootfs-encryption)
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

The `secure-boot` feature activates Advantech's `meta-secure-boot-nxp` layer from
[meta-modular-bsp-extra](https://github.com/Advantech-EECC/meta-modular-bsp-extra),
which is referenced (disabled by default) in
`vendors/advantech-europe/nxp/modular-bsp-nxp.yml`. It is a drop-in replacement for
NXP's `meta-secure-boot` reference layer (same `SIG_TOOL_PATH` / `SIG_DATA_PATH`
inputs). It extends the regular images rather than adding `*-secure-boot` image
recipes: it signs the bootloader and the kernel, and points `imx-boot` at the
signed bootloader so the `.wic` image carries it. One layer branch covers scarthgap
through wrynose.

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

### i.MX8M — HABv4

| Board | SoC | Preset | Yocto releases |
|---|---|---|---|
| ROM-5720 (db5901) | i.MX8MQ | `modular-bsp-rom5720-db5901-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5721 (db5901) | i.MX8MM | `modular-bsp-rom5721-db5901-secureboot` | scarthgap, styhead, walnascar |
| ROM-5721 1G | i.MX8MM | `modular-bsp-rom5721-1g-db5901-secureboot` | walnascar, whinlatter, wrynose |
| ROM-5721 2G | i.MX8MM | `modular-bsp-rom5721-2g-db5901-secureboot` | walnascar, whinlatter, wrynose |
| ROM-5722 (db2510) | i.MX8MP | `modular-bsp-rom5722-db2510-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720 | i.MX8MP | `modular-bsp-rsb3720-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720 4G | i.MX8MP | `modular-bsp-rsb3720-4g-secureboot` | walnascar, whinlatter, wrynose |
| RSB-3720 6G | i.MX8MP | `modular-bsp-rsb3720-6g-secureboot` | walnascar, whinlatter, wrynose |
| ECU-150A1 | i.MX8M | `modular-bsp-ecu150a1-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |

### i.MX8X / i.MX8ULP / i.MX9 / i.MX95 — AHAB

| Board | SoC | Preset | Yocto releases |
|---|---|---|---|
| ROM-2620 (ed91) | i.MX8ULP | `modular-bsp-rom2620-ed91-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-2820 (ed93) | i.MX93 | `modular-bsp-rom2820-ed93-secureboot` | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5620 (db5901) | i.MX8QXP | `modular-bsp-rom5620-db5901-secureboot` | wrynose |
| AOM-5521 A1 (db2510) | i.MX95 | `modular-bsp-aom5521a1-db2510-secureboot` | scarthgap, styhead, walnascar, whinlatter |
| AOM-5521 A2 (db2510) | i.MX95 | `modular-bsp-aom5521a2-db2510-secureboot` | walnascar, wrynose |

Every preset above is 🅿️: it has the same releases and features as the board's regular
preset, plus `secure-boot`. ROM-5720…RSB-3720 and ECU-150A1 sign with HABv4; the others with
AHAB. ROM-5620 uses its own key set (see [Key store layout](#key-store-layout)).
`modular-bsp-rom5721-2g-db5901-secureboot-enc` adds rootfs encryption on walnascar.
Known issues reported by the layer for `rootfs-encryption`: AOM-5521 A2
(signing the large kernel+initramfs image fails), ROM-5620 on wrynose (memory-map
conflict), RSB-3720 4G (minor memory-map issues).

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
sets the BitBake variables read by `meta-secure-boot-nxp`:

| BitBake variable | Value                                  |
|------------------|----------------------------------------|
| `SIG_TOOL_PATH`  | `/opt/cst`                             |
| `SIG_DATA_PATH`  | `/opt/sig-data/hab4` or `/opt/sig-data/ahab`, by SoC |

The container also has SPSDK installed. To sign AHAB images with SPSDK instead of
CST, put an `spsdk_ahab.yaml` in the `ahab/` key set and set
`SIG_TOOL_PATH = "/usr/local/bin"`. The layer recommends CST: SPSDK is very slow
on the large kernel+initramfs images used by `rootfs-encryption`.

AOM-5521 A2 (i.MX95) always signs with SPSDK (`SIG_TOOL_PATH:aom5521a2-db2510` in
`vendors/nxp/features/secure-boot/imx-secure-boot.yml`): the CST signer does not handle the i.MX95 boot container and
writes no signed image. i.MX95 fuses a SHA-512 SRK hash, so take the fuse value from
SPSDK (`nxpimage ahab verify` prints it), not from CST's `SRK_1_2_3_4_fuse.bin`.

### Key store layout

`SIG_DATA_PATH` is chosen per signing scheme, matching the layer's own `hab4` /
`ahab` overrides, so one key store serves every board:

```
$CST_KEYS_PATH/
├── hab4/             # i.MX8M (ROM-5720, ROM-5721, ROM-5722, RSB-3720, ECU-150A1)
│   ├── csf_hab4.cfg
│   ├── crts/
│   └── keys/
├── ahab/             # i.MX8QM/8X/8ULP/9 (ROM-2620, ROM-2820, AOM-5521)
│   ├── csf_ahab.cfg
│   ├── crts/
│   └── keys/
└── ahab-srk4-revoked/  # ROM-5620 (machine override): SRKs with CA flag, SRK4 revoked
    ├── csf_ahab.cfg
    ├── crts/
    └── keys/
```

If neither `csf_*.cfg` (with CST) nor `spsdk_ahab.yaml` (with SPSDK) is found, the
build stops with `Missing: .../csf_*.cfg + .../linux64/bin/cst, ...`.

The QA key sets in the internal `yocto-auto` repository (`image/demo/nxp-secure-boot/`)
fit this layout: copy `hab4_rsa2048_sha256` to `hab4/` and
`ahab_ecc256_sha256_no_ca_flag` to `ahab/` and
`ahab_ecc256_sha256_ca_flag-srk4-revoked` to `ahab-srk4-revoked/` (its `crts`, `keys` are
links to `ahab_ecc256_sha256_ca_flag`: copy their targets). Copy rather than symlink, because
links pointing outside the mount are not visible inside the container. Those keys
are for testing only. Never fuse a production board with them.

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

### Output

The `.wic` image already contains the signed bootloader (`imx-boot` is linked to
`signed-imx-boot-*`), and on AHAB boards also the signed OS container
`os_cntr_signed.bin`. Flash it as usual, e.g. `uuu -b sd_all <image>.wic.zst` or
`bmaptool copy`.

---

## Rootfs Encryption

The `rootfs-encryption` feature always includes `secure-boot` and adds the
`meta-rootfs-enc-core` and `meta-rootfs-enc-nxp` layers. Use the
`ubuntu-22.04-csb-enc` environment. It mounts the factory key pair in addition to
CST and the signing keys:

| Host variable       | Mounted at          | Contents |
|---------------------|---------------------|----------|
| `FACTORY_KEYS_PATH` | `/opt/factory-keys` | `factory-signing.key.pem`, `factory-validation.pub.pem` |

`FACTORY_KEYS_DIR` points there. Generate the pair with
`tools/gen-factory-signing-keys.sh` from meta-modular-bsp-extra. The private key signs
the rootfs digest (and, on HABv4, the DTBs). The public key goes into the initramfs.

How it works:

1. **Build:** the image has a kernel with a built-in initramfs, a plain ext4 rootfs,
   and a SHA-256 digest of that rootfs signed with the factory key.
2. **First boot (factory):** the initramfs creates a per-board key protected by the
   SoC: CAAM black key on i.MX8, ELE trusted key through OP-TEE on i.MX9. It then
   encrypts the rootfs in place with plain dm-crypt (AES-CBC, 1 KiB sectors) and
   checks the result against the signed digest. It deletes unsigned boot files,
   prints the SoC serial number and key blob three times on the console for the
   factory tooling, and powers off. A backup of the protected key blob is kept in
   two raw sectors before the first partition.
3. **Later boots:** the initramfs loads the key, maps the rootfs and switches to it.

> ⚠️ Do not power off the board during the first boot. An interrupted encryption
> needs a reflash; an encrypted board that lost its key blob is unrecoverable.
>
> The digest is only checked at the factory. AES-CBC dm-crypt gives
> confidentiality, not integrity, so it does not detect later tampering with the
> encrypted rootfs.

```bash
export CST_TOOL_PATH=/opt/nxp/cst-4.0.1
export CST_KEYS_PATH=/srv/secure-boot/keys
export FACTORY_KEYS_PATH=/srv/secure-boot/factory

bsp build modular-bsp-rom5721-2g-db5901-secureboot-enc-walnascar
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
| `AHAB: 0x16` error | AHAB container not signed | Check the `imx-boot` signing log and that the board was flashed with the new `.wic` |
| `Missing: .../csf_*.cfg + .../linux64/bin/cst` | No key set for this SoC, or CST not mounted | Check the `$CST_KEYS_PATH/hab4` or `ahab` layout and `CST_TOOL_PATH` |
| `FACTORY_KEYS_DIR not given (required for rootfs-enc)` | `rootfs-encryption` built outside `ubuntu-22.04-csb-enc` | Use that environment and set `FACTORY_KEYS_PATH` |
| `FATAL ERROR: ... Non recoverable` on first boot | Encryption interrupted or digest mismatch | Reflash the board |

---

## References

- [NXP HAB Code Signing Tool User Guide](https://www.nxp.com/docs/en/user-guide/HABCST_UG.pdf)
- [NXP Application Note AN4581 — Secure Boot on i.MX50, i.MX53, and i.MX6 (HAB)](https://www.nxp.com/docs/en/application-note/AN4581.pdf)
- [NXP Application Note AN12838 — AHAB Introduction (i.MX8ULP, i.MX9)](https://www.nxp.com/docs/en/application-note/AN12838.pdf)
- [meta-modular-bsp-extra (Advantech): meta-secure-boot-nxp, meta-rootfs-enc-*](https://github.com/Advantech-EECC/meta-modular-bsp-extra)
- [NXP AN12714 — i.MX Encrypted Storage Using CAAM Secure Keys](https://www.nxp.com/webapp/Download?colCode=AN12714)
- [NXP i.MX Linux BSP Reference Manual](https://www.nxp.com/docs/en/user-guide/IMX_LINUX_USERS_GUIDE.pdf)
- [Yocto Project Security Guide](https://docs.yoctoproject.org/dev/dev-manual/securing-images.html)
