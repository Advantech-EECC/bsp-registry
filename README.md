# Advantech BSP configurations registry

[![Validate KAS Configurations](https://github.com/Advantech-EECC/bsp-registry/actions/workflows/validate-kas-configs.yml/badge.svg)](https://github.com/Advantech-EECC/bsp-registry/actions/workflows/validate-kas-configs.yml)
[![Docker containers validation](https://github.com/Advantech-EECC/bsp-registry/actions/workflows/validate-docker-containers.yml/badge.svg)](https://github.com/Advantech-EECC/bsp-registry/actions/workflows/validate-docker-containers.yml)

A Board Support Package (`BSP`) build configuration registry defines environment variables, build systems and configurations to build BSP images. It ensures that the BSP can be consistently built and customized, providing a structured way to manage hardware features, initialization routines, and software components required for embedded systems. This registry allows reproducible builds across different environments and makes it easier to tailor BSPs for unique hardware platforms while maintaining compatibility with the broader OS stack.

The registry supports two build systems:
* **Yocto Project**: For building custom embedded Linux distributions with full control over the software stack
* **Isar**: For building Debian-based embedded systems using native Debian packaging tools

# Table of Contents

- [Advantech BSP configurations registry](#advantech-bsp-configurations-registry)
- [Table of Contents](#table-of-contents)
- [1. Build System Architecture](#1-build-system-architecture)
  - [1.1. Component Overview](#11-component-overview)
    - [1.1.1. Details](#111-details)
  - [1.2. Registry File Layout](#12-registry-file-layout)
- [2. Supported Hardware](#2-supported-hardware)
  - [2.1. NXP Boards Compatibility Matrix](#21-nxp-boards-compatibility-matrix)
    - [2.1.1. Legacy and Product-Line Presets](#211-legacy-and-product-line-presets)
    - [2.1.2. Alternative View](#212-alternative-view)
      - [2.1.2.1. Yocto releases](#2121-yocto-releases)
    - [2.1.3. OTA Update Support](#213-ota-update-support)
      - [2.1.3.1. Supported OTA Technologies](#2131-supported-ota-technologies)
      - [2.1.3.2. OTA Support Matrix](#2132-ota-support-matrix)
      - [2.1.3.3. Building Images with OTA Support](#2133-building-images-with-ota-support)
    - [2.1.4. Secure Boot Support](#214-secure-boot-support)
      - [2.1.4.1. Secure Boot Support Matrix](#2141-secure-boot-support-matrix)
      - [2.1.4.2. Building Images with Secure Boot](#2142-building-images-with-secure-boot)
  - [2.2. Isar Build System Support](#22-isar-build-system-support)
    - [2.2.1. Isar Overview](#221-isar-overview)
    - [2.2.2. Isar Hardware Support](#222-isar-hardware-support)
    - [2.2.3. Building Isar BSPs](#223-building-isar-bsps)
    - [2.2.4. Isar Container Configuration](#224-isar-container-configuration)
    - [2.2.5. Isar Resources](#225-isar-resources)
  - [2.3. MediaTek Boards Compatibility Matrix](#23-mediatek-boards-compatibility-matrix-preview)
    - [2.3.1. Building MediaTek BSPs](#231-building-mediatek-bsps)
  - [2.4. Qualcomm Boards Compatibility Matrix](#24-qualcomm-boards-compatibility-matrix)
    - [2.4.1. Building Qualcomm BSPs](#241-building-qualcomm-bsps)
  - [2.5. NVIDIA Jetson Boards Compatibility Matrix](#25-nvidia-jetson-boards-compatibility-matrix)
    - [2.5.1. Building NVIDIA Jetson BSPs](#251-building-nvidia-jetson-bsps)
  - [2.6. Rockchip Boards Compatibility Matrix](#26-rockchip-boards-compatibility-matrix)
    - [2.6.1. Building Rockchip BSPs](#261-building-rockchip-bsps)
  - [2.7. Texas Instruments Boards Compatibility Matrix](#27-texas-instruments-boards-compatibility-matrix)
    - [2.7.1. Building Texas Instruments BSPs](#271-building-texas-instruments-bsps)
  - [2.8. QEMU and Reference BSPs](#28-qemu-and-reference-bsps)
    - [2.8.1. Building QEMU BSPs](#281-building-qemu-bsps)
- [3. BSP Registry Manager](#3-bsp-registry-manager)
  - [3.1. Overview](#31-overview)
  - [3.2. Installation](#32-installation)
  - [3.3. Basic Usage](#33-basic-usage)
  - [3.4. Command Reference](#34-command-reference)
    - [3.4.1. Checkout and Validation](#341-checkout-and-validation)
- [4. HowTo Assemble BSPs](#4-howto-assemble-bsps)
  - [4.1. Host System dependencies](#41-host-system-dependencies)
    - [4.1.1. Setup Python virtual environment](#411-setup-python-virtual-environment)
      - [4.1.1.1. Advanced Tools for Managing Multiple Python Environments](#4111-advanced-tools-for-managing-multiple-python-environments)
      - [4.1.1.2. Install Python packages dependencies](#4112-install-python-packages-dependencies)
    - [4.1.2. Setting up Docker engine](#412-setting-up-docker-engine)
      - [4.1.2.1. Docker `buildx`](#4121-docker-buildx)
  - [4.2. Building BSP](#42-building-bsp)
  - [4.3. HowTo build a BSP using KAS](#43-howto-build-a-bsp-using-kas)
    - [4.3.1. Building a BSP image using KAS in a container](#431-building-a-bsp-image-using-kas-in-a-container)
    - [4.3.2. Bitbake development shell](#432-bitbake-development-shell)
  - [4.4. HowTo build a BSP using Repo Tool](#44-howto-build-a-bsp-using-repo-tool)
- [5. Advanced Topics](#5-advanced-topics)
  - [5.1. Export KAS configuration](#51-export-kas-configuration)
  - [5.2. Lock KAS configuration](#52-lock-kas-configuration)
  - [5.3. Reusing BSP Registry configurations](#53-reusing-bsp-registry-configurations)
  - [5.4. Testing layer branches with overlays](#54-testing-layer-branches-with-overlays)
- [6. Patches](#6-patches)
- [7. Links](#7-links)
  - [7.1. In This Repository](#71-in-this-repository)
  - [7.2. External](#72-external)
---

# 1. Build System Architecture

Build System Architecture defines the structure and workflow of how source code, configurations, and dependencies are transformed into deployable artifacts. The registry supports two build systems: **Yocto Project** (for custom embedded Linux distributions) and **Isar** (for Debian-based embedded systems).

## 1.1. Component Overview

The build system follows a layered architecture that ensures reproducibility, isolation, and maintainability:

```bash
┌─────────────────────────────────────────┐
│         BSP Registry Manager            │  # BSP management and container orchestration
├─────────────────────────────────────────┤
│         BSP Registry Configuration      │  # BSP Registry model definition
├─────────────────────────────────────────┤
│         KAS Configuration Files         │  # Build definitions
├─────────────────────────────────────────┤
│         Docker Container Engine         │  # Isolated build environment
├─────────────────────────────────────────┤
│    Yocto Project / Isar Build System    │  # Core build systems
├─────────────────────────────────────────┤
│   Source Layers / Debian Packages       │  # BSP components
└─────────────────────────────────────────┘
```

### 1.1.1. Details

| Layer | Purpose | Key Components |
|-------|---------|----------------|
| **BSP Registry Manager** | BSP management and container orchestration | `bsp` CLI tool (`bsp-registry-tools` package), YAML configuration, container definitions |
| **KAS Configuration Files** | Build definitions and dependencies | YAML configs for boards, distros, and features |
| **Docker Container Engine** | Isolated build environment | Consistent toolchains, isolated dependencies |
| **Yocto Project / Isar Build System** | Core build systems | Yocto: BitBake, OpenEmbedded, meta-layers; Isar: apt, dpkg, Debian packages |
| **Source Layers / Debian Packages** | BSP components | Yocto: Machine configs, recipes, kernel; Isar: Debian packages, system configuration |

## 1.2. Registry File Layout

The registry model is split across several files that are merged by the `bsp` tool through the
top-level `include:` directive of `bsp-registry.yml`:

| File | Content |
|------|---------|
| `bsp-registry.yml` | Root registry: global settings (flash, deploy, lava, environments, containers), the Yocto framework, the common Poky-based distros, the shared Yocto releases, the features and the `include:` list |
| `bsp-registry.isar.yaml` | Isar framework, the `isar-v0.11` / `isar-v1.0` distros and the Debian/Ubuntu releases |
| `bsp-registry.qemu.yaml` | `qemu` vendor, the emulated devices and their Yocto/Isar presets |
| `bsp-registry.nxp.yaml` | `nxp` vendor, the `fsl-imx-xwayland` distro and the NXP i.MX EVK devices. The `nxp-*` EVK presets are currently commented out, so no `nxp-*` preset exists |
| `bsp-registry.mediatek.yaml` | `mediatek` vendor, the MediaTek reference devices and their presets |
| `bsp-registry.qualcomm.yaml` | `qualcomm` vendor, the Qualcomm reference devices and their presets |
| `bsp-registry.rockchip.yaml` | `rockchip` vendor, the Radxa ROCK reference devices and their presets |
| `bsp-registry.advantech.yaml` | `advantech` vendor, the Advantech boards and their presets |
| `bsp-registry.advantech-aim-linux.yaml` | `advantech-aim-linux` vendor, the Advantech AIM Linux boards and their presets |
| `bsp-registry.advantech-europe.yaml` | `advantech-europe` vendor, the Advantech Europe (modular BSP) boards and their presets |
| `bsp-registry.nvidia.yaml` | `nvidia` vendor, the NVIDIA Jetson devkits and their presets |
| `bsp-registry.ti.yaml` | `ti` vendor, the TI Sitara/Jacinto EVMs (Arago `meta-ti`/`meta-arago`) and their presets |

Included files use the same schema as the root registry. Lists (`vendors`, `devices`, `bsp`, ...)
from included files are concatenated with the ones defined in the root file, so an entry must be
defined completely in a single file: entries are looked up by `slug`/`name` and the first match
wins. Only the root file carries the `specification` block.

A board is placed in the fragment of its *board* vendor, not of its SoC vendor: the Advantech
i.MX boards live in the Advantech fragments even though they are NXP based. For the same reason
the per-release `vendor_overrides` (and the vendor-specific blocks inside features such as
`secure-boot`, `rauc`, `swupdate` and `ostree`) stay in `bsp-registry.yml`: they are nested inside
release/feature entries that are shared by all vendors and therefore cannot be split out without
shadowing the shared entry. See [Registry Model](docs/registry-model.md) for the full merge
semantics.

The `include:` directive is supported by `bsp-registry-tools` since `0.1.0`, which is already the
floor declared in `requirements.txt`.

---

# 2. Supported Hardware

The BSP build system is designed to support a wide range of hardware platforms, including reference boards, evaluation kits, and custom embedded devices. Each supported target is defined through configuration files that specify processor architecture, memory layout, peripherals, and drivers, ensuring that builds are tailored to the unique requirements of the hardware.

## 2.1. NXP Boards Compatibility Matrix

The table below is derived from the presets defined in the registry (the Advantech vendor
fragments merged through the `include:` list of `bsp-registry.yml`). A ✅ means a
ready-made preset exists and can be built directly with `bsp build <preset>-<release>`.

| Board \ Yocto  | wrynose | whinlatter | walnascar | styhead | scarthgap | mickledore | kirkstone |
| -------------- |:-------:|:----------:|:---------:|:-------:|:---------:|:----------:|:---------:|
| **RSB-3720** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **RSB-3720 4G** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **RSB-3720 6G** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **ROM-2620 (ED91)** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **ROM-2820 (ED93)** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **ROM-5720 (DB5901)** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **ROM-5721 (DB5901)** | ❌ | ❌ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **ROM-5721 1G** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **ROM-5721 2G** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **ROM-5722 (DB2510)** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **AOM-5521 A1** | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| **AOM-5521 A2** | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **ECU-150** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |

**Legend:**

* ✅ **Preset available**: a preset is shipped for this board and release
* ❌ **No preset**: not available for this release

### 2.1.1. Legacy and Product-Line Presets

A number of boards additionally carry older, product-line specific presets that pin a fixed NXP
BSP revision (`vendor_release`). These are kept for reproducing existing product builds and are
not carried forward to newer Yocto releases:

| Preset | Board | Release | NXP BSP revision |
|--------|-------|---------|------------------|
| `advantech-imx8mprsb3720a1-kirkstone` | RSB-3720 A1 | kirkstone | `imx-5.15.52-2.1.0` |
| `advantech-imx8mprsb3720a2-scarthgap` | RSB-3720 A2 | scarthgap | `imx-6.6.23-2.0.0` |
| `advantech-rsb3730-mickledore` | RSB-3730 | mickledore | `imx-6.1.22-2.0.0` |
| `advantech-rsb3730-2g-mickledore` | RSB-3730 2G | mickledore | `imx-6.1.22-2.0.0` |
| `advantech-rsb3730-4g-mickledore` | RSB-3730 4G | mickledore | `imx-6.1.22-2.0.0` |
| `advantech-rom2820-a1-mickledore` | ROM-2820 A1 | mickledore | `imx-6.1.22-2.0.0` |
| `advantech-rom5721-db5901-1g-mickledore` | ROM-5721 1G | mickledore | — |
| `advantech-rom5721-db5901-2g-mickledore` | ROM-5721 2G | mickledore | — |

These presets do not take a `-<release>` suffix, because the release is already part of the
preset name (for example `bsp build advantech-rsb3730-mickledore`).

### 2.1.2. Alternative View

| **Hardware**   | **Preset** | **Supported Releases** | **Status** | **Documentation** |
|----------------|------------|-------------------------|------------|-------------------|
| **RSB-3720**    | `modular-bsp-rsb3720` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟢 Stable | [Advantech RSB-3720 Product Page](https://www.advantech.com/en-us/products/5912096e-f242-4b17-993a-1acdcaada6f6/rsb-3720/mod_d2f1b0bc-650b-449a-8ef7-b65ce4f69949) · [User Manual](https://www.manualslib.com/manual/2293645/Advantech-Rsb-3720.html) |
| **RSB-3720 4G** | `modular-bsp-rsb3720-4g` | walnascar, whinlatter, wrynose | 🟢 Stable | *(Same as RSB-3720, variant-specific)* |
| **RSB-3720 6G** | `modular-bsp-rsb3720-6g` | walnascar, whinlatter, wrynose | 🟢 Stable | *(Same as RSB-3720, variant-specific)* |
| **RSB-3720 (ROS 2)** | `modular-ros-bsp-rsb3720` | ros2-humble-scarthgap | 🟡 Development | *(Same as RSB-3720, ROS 2 Humble image)* |
| **RSB-3730**    | `advantech-rsb3730-mickledore` | mickledore | 🟡 Development | [Advantech RSB-3730 Product Page](https://www.advantech.com/en-eu/products/5912096e-f242-4b17-993a-1acdcaada6f6/rsb-3730/mod_5d7887e6-b7e3-427c-8729-b81ac7d89ccd) · [RSB-3730 User Manual (PDF)](https://advdownload.advantech.com/productfile/Downloadfile4/1-2HACYHA/RSB-3730_User_Manual_Eng_yocto%20Ed.1_FINAL.pdf) · [Yocto BSP Guide](https://ess-wiki.advantech.com.tw/view/Yocto_Linux_BSP_Ver.A_User_Guide_for_RSB-3730_series-Yocto_4.2) |
| **ROM-2620**    | `modular-bsp-rom2620-ed91` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟢 Stable | [Advantech ROM-2620 Product Page](https://www.advantech.com/en-eu/products/8fc6f753-ca1d-49f9-8676-10d53129570f/rom-2620/mod_294031c8-4a21-4b95-adf2-923c412ef761) |
| **ROM-2820**    | `modular-bsp-rom2820-ed93` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟢 Stable | [Advantech ROM-2820 Product Page](https://www.advantech.com/en-eu/products/8fc6f753-ca1d-49f9-8676-10d53129570f/rom-2820/mod_bb82922e-d3a2-49d7-80ff-dc57f400185e) |
| **ROM-5720**    | `modular-bsp-rom5720-db5901` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟢 Stable | [Advantech ROM-5720 Product Page](https://www.advantech.com/en-eu/products/77b59009-31a9-4751-bee1-45827a844421/rom-5720/mod_4fbfe9fa-f5b2-4ba8-940e-e47585ad0fef) |
| **ROM-5721**    | `modular-bsp-rom5721-db5901` | scarthgap, styhead, walnascar | 🟢 Stable | [Advantech ROM-5721 Product Page](https://www.advantech.com/en-eu/products/77b59009-31a9-4751-bee1-45827a844421/rom-5721/mod_271dbc68-878b-486d-85cf-30cc9f1f8f16) |
| **ROM-5721 1G** | `modular-bsp-rom5721-1g-db5901` | walnascar, whinlatter, wrynose | 🟢 Stable | *(Same as ROM-5721, variant-specific)* |
| **ROM-5721 2G** | `modular-bsp-rom5721-2g-db5901` | walnascar, whinlatter, wrynose | 🟢 Stable | *(Same as ROM-5721, variant-specific)* |
| **ROM-5722**    | `modular-bsp-rom5722-db2510` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟢 Stable | [Advantech ROM-5722 Product Page](https://www.advantech.com/en-eu/products/77b59009-31a9-4751-bee1-45827a844421/rom-5722/mod_11aa0c77-868e-4014-8151-ac7a7a1c5c1b) |
| **AOM-5521 (DB2510)** | `modular-bsp-aom5521a1-db2510` | scarthgap, styhead, walnascar, whinlatter | 🟢 Stable | [Advantech AOM-5521 Product Page](https://www.advantech.com/en-eu/products/77b59009-31a9-4751-bee1-45827a844421/aom-5521/mod_75b36e99-ac3f-4801-8b2b-1706ade1025d) |
| **AOM-5521 (DB2510)** | `modular-bsp-aom5521a2-db2510` | walnascar, wrynose | 🟢 Stable | [Advantech AOM-5521 Product Page](https://www.advantech.com/en-eu/products/77b59009-31a9-4751-bee1-45827a844421/aom-5521/mod_75b36e99-ac3f-4801-8b2b-1706ade1025d) |
| **AOM-5521 A1** | `advantech-imx95aom5521a1` | scarthgap, walnascar | 🟡 Development | *(Same as above)* |
| **AOM-5521 A2** | `advantech-imx95aom5521a2` | walnascar | 🟡 Development | *(Same as above)* |
| **AOM-2521 B0** | `modular-bsp-aom2521b0` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟡 Development | [Advantech AOM-2521 Product Page](https://www.advantech.com/en/products/som/aom-2521) |
| **AOM-2521 B0** | `advantech-imx95aom2521b0` | walnascar, whinlatter | 🟡 Development | [Advantech AOM-2521 Product Page](https://www.advantech.com/en/products/som/aom-2521) |
| **ECU-150**     | `modular-bsp-ecu150a1` | scarthgap, styhead, walnascar, whinlatter, wrynose | 🟡 Development | [Advantech ECU-150 Product page](https://www.advantech.com/en-us/products/7332cf9e-bf70-4a79-b0b6-fd8a2182cd72/ecu-150/mod_7af3b0b8-4e52-4ed2-bbdc-22ad3222def0) |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🔴 **EOL**: End of Life, not recommended for new projects

#### 2.1.2.1. Yocto releases

This list below covers the most recent and commonly referenced Yocto releases:

* [Wrynose (Yocto 6.0 LTS)](https://docs.yoctoproject.org/wrynose/releases.html)  
* [Whinlatter (Yocto 5.3)](https://docs.yoctoproject.org/whinlatter/releases.html)  
* [Walnascar (Yocto 5.2)](https://docs.yoctoproject.org/walnascar/releases.html)  
* [Styhead (Yocto 5.1)](https://docs.yoctoproject.org/dev/migration-guides/release-5.1.html)  
* [Scarthgap (Yocto 5.0 LTS)](https://docs.yoctoproject.org/scarthgap/releases.html)  
* [Mickledore (Yocto 4.2)](https://docs.yoctoproject.org/mickledore/releases.html)  
* [Kirkstone (Yocto 4.0 LTS)](https://docs.yoctoproject.org/kirkstone/releases.html)  

The full overview of Yocto releases can be found here https://www.yoctoproject.org/development/releases/

### 2.1.3. OTA Update Support

The BSP registry includes Over-The-Air (OTA) update configurations for supported boards. OTA updates enable remote software updates without physical access to devices, critical for production deployments.

#### 2.1.3.1. Supported OTA Technologies

* **RAUC** (Robust Auto-Update Controller): A safe and reliable software update framework that supports atomic updates with rollback capabilities
* **SWUpdate**: A software update framework designed for embedded systems with support for multiple update strategies
* **OSTree**: An upgrade system for Linux-based operating systems that performs atomic upgrades of complete filesystem trees

#### 2.1.3.2. OTA Support Matrix

The registry distinguishes two levels of support:

* **🅿️ Preset** — a ready-made preset exists; build it directly with `bsp build <preset>-<release>`
* **➕ Composable** — the OTA feature is supported on the board and can be enabled by adding the
  feature to the preset's `features:` list in its registry fragment
  (`bsp-registry.advantech-europe.yaml`), or by composing the feature
  fragment manually with KAS. No preset is shipped today.

| Board | RAUC | SWUpdate | OSTree | Supported Releases |
|-------|:----:|:--------:|:------:|-------------------|
| **RSB-3720** | 🅿️ | 🅿️ | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| **RSB-3720 4G** | ➕ | ➕ | ➕ | walnascar, whinlatter, wrynose |
| **RSB-3720 6G** | ➕ | ➕ | ➕ | walnascar, whinlatter, wrynose |
| **ROM-2620 (ED91)** | ➕ | ➕ | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| **ROM-2820 (ED93)** | ➕ | ➕ | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| **ROM-5720 (DB5901)** | ➕ | ➕ | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| **ROM-5721 1G** | ➕ | ➕ | ➕ | walnascar, whinlatter, wrynose |
| **ROM-5721 2G** | ➕ | ➕ | ➕ | walnascar, whinlatter, wrynose |
| **ROM-5722 (DB2510)** | ➕ | ➕ | ➕ | scarthgap, styhead, walnascar, whinlatter, wrynose |

The three presets shipped today are `modular-bsp-rauc-rsb3720`, `modular-bsp-swupdate-rsb3720`
and `modular-bsp-ostree-rsb3720`, each available for scarthgap through wrynose. Every Qualcomm
preset also enables the `ostree` feature.

The corresponding feature fragments live under `features/ota/`:

| Feature | Registry feature | Fragment |
|---------|------------------|----------|
| RAUC | `rauc` | `features/ota/rauc/rauc.yml` |
| SWUpdate | `swupdate` | `features/ota/swupdate/swupdate.yml` |
| OSTree | `ostree` | `features/ota/ostree/ostree.yml` |

OSTree additionally carries per-release compatibility fragments:
`features/ota/ostree/ostree-scarthgap.yml`, `features/ota/ostree/ostree-styhead.yml`,
`features/ota/ostree/ostree-walnascar.yml`, `features/ota/ostree/ostree-whinlatter.yml` and
`features/ota/ostree/ostree-wrynose.yml`.

#### 2.1.3.3. Building Images with OTA Support

To build a BSP image with OTA support, use the `bsp` command:

```bash
# List all available OTA configurations
bsp list | grep -E 'rauc|swupdate|ostree'

# Build RSB-3720 with RAUC support
bsp build modular-bsp-rauc-rsb3720-walnascar

# Build RSB-3720 with SWUpdate support
bsp build modular-bsp-swupdate-rsb3720-styhead

# Build RSB-3720 with OSTree support
bsp build modular-bsp-ostree-rsb3720-scarthgap
```

### 2.1.4. Secure Boot Support

NXP-based Advantech Europe boards support cryptographic boot-image signing via
**HAB** (High Assurance Boot, i.MX8M) and **AHAB** (Advanced High Assurance Boot,
i.MX8X and i.MX9 / i.MX95), using Advantech's `meta-secure-boot-nxp` layer. The
`rootfs-encryption` feature adds per-board, SoC-protected encryption of the root
filesystem on top (`meta-rootfs-enc-*` layers).

📖 **See [docs/secure-boot.md](docs/secure-boot.md)** for full instructions including:
- Obtaining and configuring the NXP Code Signing Tool (CST)
- Generating SRK keys and certificates
- Required environment variables
- Board fusing / provisioning procedures
- Rootfs encryption (factory keys, first-boot flow)
- CI / Azure Pipelines integration

#### 2.1.4.1. Secure Boot Support Matrix

As with OTA, the registry distinguishes a shipped preset from a supported-but-composable
configuration:

* **🅿️ Preset** — a ready-made secure-boot preset exists
* **➕ Composable** — the board supports signing; enable it by adding the `secure-boot` feature to
  the preset's `features:` list in its registry fragment, or by composing
  `features/secure-boot/secure-boot.yml` with KAS

| Board | SoC | Secure Boot | Support | Yocto Releases |
|---|---|---|:-:|---|
| ROM-5720 (db5901) | i.MX8MQ | HABv4 | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5721 (db5901) | i.MX8MM | HABv4 | 🅿️ | scarthgap, styhead, walnascar |
| ROM-5721 1G | i.MX8MM | HABv4 | 🅿️ | walnascar, whinlatter, wrynose |
| ROM-5721 2G | i.MX8MM | HABv4 | 🅿️ | walnascar, whinlatter, wrynose |
| ROM-5722 (db2510) | i.MX8MP | HABv4 | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720 | i.MX8MP | HABv4 | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| RSB-3720 4G | i.MX8MP | HABv4 | 🅿️ | walnascar, whinlatter, wrynose |
| RSB-3720 6G | i.MX8MP | HABv4 | 🅿️ | walnascar, whinlatter, wrynose |
| ECU-150A1 | i.MX8M | HABv4 | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-2620 (ed91) | i.MX8ULP | AHAB | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-2820 (ed93) | i.MX93 | AHAB | 🅿️ | scarthgap, styhead, walnascar, whinlatter, wrynose |
| ROM-5620 (db5901) | i.MX8QXP | AHAB | 🅿️ | wrynose |
| AOM-5521 A1 (db2510) | i.MX95 | AHAB | 🅿️ | scarthgap, styhead, walnascar, whinlatter |
| AOM-5521 A2 (db2510) | i.MX95 | AHAB | 🅿️ | walnascar, wrynose |

Each board has a `modular-bsp-<board>-secureboot` preset with the same releases and
features as its regular preset, plus `secure-boot`; see [docs/secure-boot.md](docs/secure-boot.md)
for the preset names. `modular-bsp-rom5721-2g-db5901-secureboot-enc` adds rootfs encryption
(walnascar).

#### 2.1.4.2. Building Images with Secure Boot

```bash
# Export signing environment variables before building
export CST_TOOL_PATH=/opt/cst     # NXP Code Signing Tool
export CST_KEYS_PATH=/opt/cst-keys  # hab4/ and ahab/ key sets, see docs/secure-boot.md

# Build a signed image (example: ROM-5721, Walnascar release)
bsp build  modular-bsp-rom5721-2g-db5901-secureboot-walnascar

# Signed image with rootfs encryption: also needs the factory key pair
export FACTORY_KEYS_PATH=/opt/factory-keys  # factory-signing.key.pem + factory-validation.pub.pem
bsp build  modular-bsp-rom5721-2g-db5901-secureboot-enc-walnascar
```

## 2.2. Isar Build System Support

In addition to Yocto-based BSPs, this registry supports **Isar** (Integration System for Automated Root filesystem generation), a build system specifically designed for creating Debian-based embedded Linux systems. Isar uses Debian's native packaging tools (apt, dpkg) rather than BitBake, providing a more familiar environment for developers experienced with Debian/Ubuntu systems.

### 2.2.1. Isar Overview

📖 **For detailed information**, see the **[Isar Directory README](isar/README.md)** which includes comprehensive documentation on configuration, build architecture, and ASCII diagrams of the image generation process.

**Key Features:**
* Native Debian package management (apt/dpkg)
* Supports multiple Debian-based distributions (Debian, Ubuntu)
* Faster build times for Debian-familiar developers
* Direct access to Debian package ecosystem
* Cross-compilation support for ARM, ARM64, x86, and x86-64 architectures

**Supported Distributions:**
* Debian (Bookworm, Bullseye, Buster, Trixie, Sid)
* Ubuntu (Focal, Jammy, Noble)
* Raspberry Pi OS (Bookworm, Bullseye) — 🟡 preview, no preset yet

Of these, the registry currently exposes `debian-trixie`, `ubuntu-jammy` and `ubuntu-noble` as
Isar releases. The remaining fragments are available for manual KAS composition.

### 2.2.2. Isar Hardware Support

The registry includes Isar-based BSP configurations for the following targets:

| Hardware | Distribution | Status | BSP Name |
|----------|-------------|--------|----------|
| **QEMU ARM64** | Debian Trixie | ✅ Ready | `isar-qemuarm64-debian-trixie` |
| **QEMU x86-64** | Debian Trixie | ✅ Ready | `isar-qemuamd64-debian-trixie` |
| **QEMU x86-64** | Ubuntu Noble | ✅ Ready | `isar-qemuamd64-ubuntu-noble` |
| **QEMU x86-64** | Ubuntu Jammy | ✅ Ready | `isar-qemuamd64-ubuntu-jammy` |

**Status Legend:**
* ✅ **Ready**: Functional and available for testing/development

All Isar presets currently target QEMU. Real hardware can be added through the
[meta-modular-bsp-isar](https://github.com/Advantech-EECC/meta-modular-bsp-isar) layer by
registering a device and a preset in a registry fragment (for example
`bsp-registry.qemu.yaml`, where the current Isar devices and presets live).

### 2.2.3. Building Isar BSPs

Isar builds require privileged container execution to support Debian package management operations. The registry handles this automatically when using Isar-enabled containers.

**Example: Build QEMU ARM64 with Debian Trixie**
```bash
bsp build isar-qemuarm64-debian-trixie
```

**Example: Build QEMU x86-64 with Ubuntu Noble**
```bash
bsp build isar-qemuamd64-ubuntu-noble
```

### 2.2.4. Isar Container Configuration

Isar builds use the `isar-debian-13` container, which is automatically configured with:
* Privileged mode for package management operations
* Based on official kas-isar container images
* KAS version 5.5
* Debian Trixie base distribution
* Extra runtime arguments for TUN/TAP networking, required to run the built image under QEMU

The container definition in `bsp-registry.yml`:
```yaml
- isar-debian-13:
    file: Dockerfile.isar.debian
    image: "advantech/bsp-registry/isar/debian-13/kas:5.5"
    privileged: true
    runtime_args: "-p 2222:2222 --device=/dev/net/tun --cap-add=NET_ADMIN"
    args:
      - name: "KAS_VERSION"
        value: "5.5"
      - name: "DISTRO"
        value: "debian-trixie"
```

### 2.2.5. Isar Resources

* **[Isar Directory README](isar/README.md)** - Comprehensive guide to Isar configuration, build process diagrams, and advanced topics
* [Isar Documentation](https://github.com/ilbers/isar/blob/master/doc/user_manual.md)
* [Isar GitHub Repository](https://github.com/ilbers/isar)
* [Advantech Isar Modular BSP](https://github.com/Advantech-EECC/meta-modular-bsp-isar)

## 2.3. MediaTek Boards Compatibility Matrix [preview]

The BSP registry supports MediaTek-based boards through the **MediaTek AIoT Rity** BSP stack. The
current integration targets the Yocto **Scarthgap** release and uses the upstream Rity v25.0 layer
set. For detailed configuration, see the [MediaTek vendor README](vendors/mediatek/README.md) and the
[Advantech MediaTek overlay README](vendors/advantech-europe/mediatek/README.md).

| Board \ Yocto  | scarthgap | Status        |
| -------------- | :-------: | ------------- |
| **Genio 350 EVK** | 🅿️    | 🟡 Development |
| **Genio 510 EVK** | 🅿️    | 🟡 Development |
| **Genio 700 EVK** | 🅿️    | 🟡 Development |
| **Genio 1200 EVK** | 🅿️    | 🟡 Development |
| **RSB-3810**   |     🅿️     | 🟡 Development |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🅿️ **Preset available**: a preset is shipped for this board and release

| **Hardware**         | **Preset** | **Supported Releases** | **Status**       | **Documentation** |
|----------------------|------------|------------------------|------------------|-------------------|
| **Genio 350 EVK**    | `mediatek-genio-350-evk` | scarthgap | 🟡 Development   | [MediaTek Genio 350 EVK](https://mediatek.gitlab.io/aiot/doc/aiot-dev-guide/master/hw/g350-evk.html) |
| **Genio 510 EVK**    | `mediatek-genio-510-evk` | scarthgap | 🟡 Development   | [MediaTek Genio 510 EVK](https://mediatek.gitlab.io/aiot/doc/aiot-dev-guide/master/hw/g510-evk.html) |
| **Genio 700 EVK**    | `mediatek-genio-700-evk` | scarthgap | 🟡 Development   | [MediaTek Genio 700 EVK](https://mediatek.gitlab.io/aiot/doc/aiot-dev-guide/master/hw/g700-evk.html) |
| **Genio 1200 EVK**   | `mediatek-genio-1200-evk` | scarthgap | 🟡 Development   | [MediaTek Genio 1200 EVK](https://mediatek.gitlab.io/aiot/doc/aiot-dev-guide/master/hw/g1200-evk.html) |
| **RSB-3810**         | `modular-bsp-rsb3810` | scarthgap | 🟡 Development   | [Advantech RSB-3810](https://ess-wiki.advantech.com.tw/view/AIM-Linux/RSB-3810) |

### 2.3.1. Building MediaTek BSPs

```bash
# List available MediaTek BSPs
bsp list | grep -i mediatek

# Build MediaTek Genio 350 EVK (scarthgap)
bsp build mediatek-genio-350-evk-scarthgap

# Build MediaTek Genio 1200 EVK (scarthgap)
bsp build mediatek-genio-1200-evk-scarthgap

# Build Advantech RSB-3810 (scarthgap)
bsp build modular-bsp-rsb3810-scarthgap
```

---

## 2.4. Qualcomm Boards Compatibility Matrix

The Qualcomm modular BSP for the Advantech AOM-5721 uses **QLI 2.0 on Wrynose**, while the legacy Advantech Qualcomm BSP uses **QLI 1.6 Ver.1.2 on Scarthgap**.

See the [Advantech Qualcomm README](vendors/advantech-europe/qualcomm/README.md)
and the [Qualcomm vendor README](vendors/qualcomm/README.md).

| Board \ Yocto         | scarthgap | wrynose | Status        |
| --------------------- | :-------: | :-------: | ------------- |
| **QCM6490 IDP**       |     🅿️     | — | 🟡 Development |
| **QCS615 ADP Air**    |     🅿️     | — | 🟡 Development |
| **IQ-615 EVK**        |     🅿️     | — | 🟡 Development |
| **QCS6490 RB3gen2**   |     🅿️     | — | 🟡 Development |
| **IQ-8275 EVK**       |     🅿️     | — | 🟡 Development |
| **IQ-8300 EVK (Monza)** |   🅿️     | — | 🟡 Development |
| **QCS8300 Ride SX**   |     🅿️     | — | 🟡 Development |
| **IQ-9075 EVK**       |     🅿️     | — | 🟡 Development |
| **QCS9075 Ride SX**   |     🅿️     | — | 🟡 Development |
| **QCS9100 Ride SX**   |     🅿️     | — | 🟡 Development |
| **AOM-2721**          |     🔍     | — | 🔍 Preview     |
| **AOM-5721-A1-QCS6490 / AOM-DB6700-A1** | — | 🅿️ | 🟡 Development |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🔍 **Preview**: Device and machine config exist in the registry, but no preset is wired up yet,
  so the board does not appear in `bsp list` and must be composed manually with KAS

| **Hardware**          | **Preset** | **Supported Releases** | **Status**     | **Documentation** |
|-----------------------|------------|------------------------|----------------|-------------------|
| **QCM6490 IDP**       | `qcm6490-idp` | scarthgap | 🟡 Development | [Qualcomm QCM6490](https://www.qualcomm.com/products/internet-of-things/industrial/industrial-automation/qcm6490) |
| **QCS615 ADP Air**    | `qcs615-adp-air` | scarthgap | 🟡 Development | [Qualcomm QCS615](https://www.qualcomm.com/products/automotive/qcs615) |
| **IQ-615 EVK**        | `qcs615-iq-615-evk` | scarthgap | 🟡 Development | [Qualcomm IQ-615](https://www.qualcomm.com/developer/hardware/iq-615-development-kit) |
| **QCS6490 RB3gen2**   | `qcs6490-rb3gen2-core-kit`, `qcs6490-rb3gen2-industrial-kit`, `qcs6490-rb3gen2-vision-kit` | scarthgap | 🟡 Development | [Qualcomm RB3gen2 Vision Kit](https://www.qualcomm.com/developer/hardware/rb3-gen-2-development-kit) |
| **IQ-8275 EVK**       | `qcs8275-iq-8275-evk`, `qcs8275-iq-8275-evk-ifp`, `qcs8275-iq-8275-evk-pro-sku`, `qcs8275-iq-8275-evk-pro-sku-ifp` | scarthgap | 🟡 Development | [Qualcomm IQ-8275](https://www.qualcomm.com/developer/hardware/iq-8275-evk) |
| **IQ-8300 EVK (Monza)** | `monaco-monza` | scarthgap | 🟡 Development | [Qualcomm QCS8300](https://www.qualcomm.com/products/automotive/qcs8300) |
| **QCS8300 Ride SX**   | `qcs8300-ride-sx` | scarthgap | 🟡 Development | [Qualcomm Ride SX](https://www.qualcomm.com/developer/hardware/ride-sx-development-kit) |
| **IQ-9075 EVK**       | `qcs9075-iq-9075-evk`, `qcs9075-iq-9075-evk-ifp` | scarthgap | 🟡 Development | [Qualcomm IQ-9075](https://www.qualcomm.com/developer/hardware/iq-9075-evk) |
| **QCS9075 Ride SX**   | `qcs9075-ride-sx` | scarthgap | 🟡 Development | [Qualcomm Ride SX](https://www.qualcomm.com/developer/hardware/ride-sx-development-kit) |
| **QCS9100 Ride SX**   | `qcs9100-ride-sx` | scarthgap | 🟡 Development | [Qualcomm Ride SX](https://www.qualcomm.com/developer/hardware/ride-sx-development-kit) |
| **AOM-2721**          | *(none — `aom2721` device only)* | — | 🔍 Preview | [Advantech AOM-2721 Product Page](https://www.advantech.com/en/products/som/aom-2721) |
| **AOM-5721-A1-QCS6490 / AOM-DB6700-A1** | `modular-bsp-aom5721-qcs6490-db6700-wrynose` | wrynose (qli-2.0) | 🟡 Development | [Advantech Qualcomm modular BSP](vendors/advantech-europe/qualcomm/README.md) |

### 2.4.1. Building Qualcomm BSPs

Using bsp-registry:

```bash
# List available Qualcomm BSPs
bsp list | grep -i qualcomm

# Build the Advantech modular BSP (wrynose)
bsp build modular-bsp-aom5721-qcs6490-db6700-wrynose

# Build Qualcomm QCS6490 RB3gen2 EVK (scarthgap)
bsp build qcs6490-rb3gen2-vision-kit-scarthgap
```

Using plain kas: export the preset into a single, self-contained kas file and
build it with `kas` (or `kas-container`, which brings its own build host):

```bash
# Export the resolved kas configuration (layers, pinned revisions, local.conf, targets)
bsp export modular-bsp-aom5721-qcs6490-db6700-wrynose -o aom5721.yml

# Build the targets listed in the file
# (core-image-minimal, qcom-multimedia-proprietary-image)
kas-container build aom5721.yml

# ...or build a single image
kas-container build aom5721.yml --target core-image-minimal
```

---

## 2.5. NVIDIA Jetson Boards Compatibility Matrix

The BSP registry supports **NVIDIA Jetson** platforms through the community
**[OE4T](https://github.com/OE4T)** layers (`meta-tegra`, `meta-tegra-community`) and the full
**`tegra-demo-distro`** distribution (`tegrademo`). For detailed configuration, see the
[NVIDIA vendor README](vendors/nvidia/README.md).

Orin (JetPack 6 / L4T r36.x) is supported across all Yocto releases from scarthgap to wrynose.
Xavier (JetPack 5 / L4T r35.x) is available on **scarthgap only**, because NVIDIA's Xavier
support lives on the OE4T `*-l4t-r35.x` branches, which only exist for kirkstone and scarthgap.

| Board \ Yocto              | scarthgap | styhead | walnascar | whinlatter | wrynose | Status        |
| -------------------------- | :-------: | :-----: | :-------: | :--------: | :-----: | ------------- |
| **Jetson AGX Orin**        |     🅿️     |    🅿️    |     🅿️     |     🅿️      |    🅿️    | 🟡 Development |
| **Jetson Orin Nano**       |     🅿️     |    🅿️    |     🅿️     |     🅿️      |    🅿️    | 🟡 Development |
| **Jetson Orin Nano NVMe**  |     🅿️     |    🅿️    |     🅿️     |     🅿️      |    🅿️    | 🟡 Development |
| **Jetson AGX Xavier**      |     🅿️     |    ❌    |     ❌     |     ❌      |    ❌    | 🟡 Development |
| **Jetson Xavier NX**       |     🅿️     |    ❌    |     ❌     |     ❌      |    ❌    | 🟡 Development |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🅿️ **Preset available**: a preset is shipped for this board and release
* ❌ **Unsupported**: Not available for this Yocto release

| **Hardware**              | **Preset** | **Supported Releases**                             | **JetPack / L4T**     | **Status**     | **Documentation** |
|---------------------------|------------|----------------------------------------------------|-----------------------|----------------|-------------------|
| **Jetson AGX Orin**       | `jetson-agx-orin-devkit` | scarthgap, styhead, walnascar, whinlatter, wrynose | JetPack 6 / L4T r36.x | 🟡 Development | [NVIDIA Jetson Orin](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/) |
| **Jetson Orin Nano**      | `jetson-orin-nano-devkit` | scarthgap, styhead, walnascar, whinlatter, wrynose | JetPack 6 / L4T r36.x | 🟡 Development | [NVIDIA Jetson Orin Nano](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/) |
| **Jetson Orin Nano NVMe** | `jetson-orin-nano-devkit-nvme` | scarthgap, styhead, walnascar, whinlatter, wrynose | JetPack 6 / L4T r36.x | 🟡 Development | *(Same as Jetson Orin Nano, NVMe boot variant)* |
| **Jetson AGX Xavier**     | `jetson-agx-xavier-devkit` | scarthgap                                          | JetPack 5 / L4T r35.x | 🟡 Development | [NVIDIA Jetson Xavier](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-agx-xavier/) |
| **Jetson Xavier NX**      | `jetson-xavier-nx-devkit` | scarthgap                                          | JetPack 5 / L4T r35.x | 🟡 Development | [NVIDIA Jetson Xavier NX](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-xavier-nx/) |

### 2.5.1. Building NVIDIA Jetson BSPs

```bash
# List available NVIDIA Jetson BSPs
bsp list | grep -i jetson

# Build Jetson AGX Orin (JetPack 6, scarthgap)
bsp build jetson-agx-orin-devkit-scarthgap

# Build Jetson AGX Xavier (JetPack 5, scarthgap only)
bsp build jetson-agx-xavier-devkit-scarthgap

# Build Jetson Orin Nano on the latest release (wrynose)
bsp build jetson-orin-nano-devkit-wrynose
```
---

## 2.6. Rockchip Boards Compatibility Matrix

The BSP registry supports **Rockchip** platforms through the community
[`meta-rockchip`](https://git.yoctoproject.org/meta-rockchip) layer maintained on
`git.yoctoproject.org`, which builds **mainline U-Boot and `linux-yocto`** with **Mesa**
(Panfrost/Panthor) graphics. For detailed configuration, see the
[Rockchip vendor README](vendors/rockchip/README.md).

> Note that a second, unrelated layer is also called `meta-rockchip`
> ([`JeffyCN/meta-rockchip`](https://github.com/JeffyCN/meta-rockchip), Rockchip BSP kernel plus
> proprietary `libmali`). It is **not** used by this registry.

Coverage spans **scarthgap**, **walnascar** and **wrynose**. The layer also carries `styhead` and
`whinlatter` branches, but they are deliberately not offered: `styhead` is an EOL non-LTS release,
and `whinlatter` is a stub branch that never received the fixes present on `wrynose`.

| Board \ Yocto        | scarthgap | walnascar | wrynose | Status        |
| -------------------- | :-------: | :-------: | :-----: | ------------- |
| **Radxa ROCK 5B**    |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **Radxa ROCK 3A**    |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **Radxa ROCK Pi 4C** |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **Advantech RSB-4810** |    ❌     |     ❌     |    🅿️    | 🧪 Preliminary |
| **Advantech ROM-6881** |    ❌     |     ❌     |    ❌    | 📅 Planned   |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🧪 **Preliminary**: a preset is shipped, but it has not been build- or boot-tested
* 📅 **Planned**: board is planned, but no device or preset exists in the registry yet
* 🅿️ **Preset available**: a preset is shipped for this board and release
* ❌ **Not offered**: no preset for this board/release combination

| **Hardware**         | **Preset** | **SoC** | **Supported Releases** | **Boot chain** | **Status**     | **Documentation** |
|----------------------|------------|---------|------------------------|----------------|----------------|-------------------|
| **Radxa ROCK 5B**    | `rock-5b` | RK3588 | scarthgap, walnascar, wrynose | rkbin blobs (TF-A, OP-TEE, DDR init) | 🟡 Development | [Radxa ROCK 5B](https://radxa.com/products/rock5/5b) |
| **Radxa ROCK 3A**    | `rock-3a` | RK3568 | scarthgap, walnascar, wrynose | rkbin blobs (TF-A, OP-TEE, DDR init) | 🟡 Development | [Radxa ROCK 3A](https://radxa.com/products/rock3/3a) |
| **Radxa ROCK Pi 4C** | `rock-pi-4c` | RK3399 | scarthgap, walnascar, wrynose | fully open source | 🟡 Development | [Radxa ROCK Pi 4](https://radxa.com/products/rock4) |
| **Advantech RSB-4810** | `modular-bsp-rsb4810` | RK3568 | wrynose | rkbin blobs (TF-A, OP-TEE, DDR init) | 🧪 Preliminary | [Advantech Rockchip README](vendors/advantech-europe/rockchip/README.md) |
| **Advantech AOM-5841 (DB2510)** | `modular-bsp-aom5841-db2510` | RK3576 | wrynose | rkbin blobs (TF-A, DDR init) | 🧪 Preliminary | [Advantech Rockchip README](vendors/advantech-europe/rockchip/README.md) |
| **Advantech ROM-6881-DB2510** | *(none — planned, not yet in the registry)* | RK3588 | — | rkbin blobs (TF-A, OP-TEE, DDR init) | 📅 Planned | [Advantech Rockchip README](vendors/advantech-europe/rockchip/README.md) |

The RK3568 and RK3588 machine includes set `ROCKCHIP_CLOSED_TPL = "1"`, which pulls proprietary
`rockchip-rkbin` binaries into the boot chain. RK3399 does not, and builds entirely from source.
See [binary blobs and licensing](vendors/rockchip/README.md#binary-blobs-and-licensing).

The Advantech RSB-4810 is not a `meta-rockchip` machine. It is added by the Advantech overlay
layer [`meta-modular-bsp-rockchip`](https://github.com/miketsukerman/meta-modular-bsp-rockchip),
which declares its own `eecc-rockchip` layer collection on top of the community layer and is
compatible with `wrynose` only. Support is preliminary: the board devicetree is carried by the
overlay rather than by mainline, and no peripheral has been validated on hardware. See the
[Advantech Rockchip README](vendors/advantech-europe/rockchip/README.md).

### 2.6.1. Building Rockchip BSPs

```bash
# List available Rockchip BSPs
bsp list | grep -iE 'rock-'

# Build Radxa ROCK 5B (RK3588, scarthgap)
bsp build rock-5b-scarthgap

# Build Radxa ROCK Pi 4C (RK3399, walnascar)
bsp build rock-pi-4c-walnascar

# Build Radxa ROCK 3A (RK3568, wrynose)
bsp build rock-3a-wrynose

# Build Advantech RSB-4810 (RK3568, wrynose)
bsp build modular-bsp-rsb4810-wrynose

# Build Advantech AOM-5841 on SOM-DB2510 (RK3576, wrynose)
bsp build modular-bsp-aom5841-db2510-wrynose
```

Each build emits `.wic` plus `.wic.bmap`, so images can be written directly with
`bsp flash rock-5b-scarthgap` (equivalently `bmaptool copy <image>.wic <device>`).

---

## 2.7. Texas Instruments Boards Compatibility Matrix

The BSP registry supports **Texas Instruments** Sitara and Jacinto processors through the
**[Arago Project](https://www.arago-project.org/)** layers (`meta-ti`, `meta-arago`) and the
`arago` reference distribution. For detailed configuration, see the
[TI vendor README](vendors/ti/README.md).

The TI Arago layers are maintained on the `kirkstone` (Yocto 4.0 LTS), `scarthgap`
(Yocto 5.0 LTS) and `wrynose` (Yocto 6.0) branches, so the registry exposes the TI EVMs on
those releases.

| Board \ Yocto         | kirkstone | scarthgap | wrynose | Status        |
| --------------------- | :-------: | :-------: | :-----: | ------------- |
| **AM62x EVM**         |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **AM64x EVM**         |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **J721e (TDA4VM) EVM**|     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **J722S (AM67x) EVM** |     🅿️     |     🅿️     |    🅿️    | 🟡 Development |
| **Advantech ECU-1270**|     ❌     |     🅿️     |    ❌    | 🧪 Preliminary |

**Status Legend:**

* 🟢 **Stable**: Production-ready, fully tested and supported
* 🟡 **Development**: Under active development, may have limitations
* 🧪 **Preliminary**: a preset is shipped, but it has not been build- or boot-tested
* 🅿️ **Preset available**: a preset is shipped for this board and release
* ❌ **Unsupported**: Not available for this Yocto release

| **Hardware**           | **Preset**   | **Supported Releases** | **SoC**            | **Status**     | **Documentation** |
|------------------------|--------------|------------------------|--------------------|----------------|-------------------|
| **AM62x EVM**          | `am62xx-evm` | kirkstone, scarthgap, wrynose | Sitara AM62x       | 🟡 Development | [TI AM62x](https://www.ti.com/product/AM625) |
| **AM64x EVM**          | `am64xx-evm` | kirkstone, scarthgap, wrynose | Sitara AM64x       | 🟡 Development | [TI AM64x](https://www.ti.com/product/AM6442) |
| **J721e (TDA4VM) EVM** | `j721e-evm`  | kirkstone, scarthgap, wrynose | Jacinto J721e      | 🟡 Development | [TI TDA4VM](https://www.ti.com/product/TDA4VM) |
| **J722S (AM67x) EVM**  | `j722s-evm`  | kirkstone, scarthgap, wrynose | AM67x / J722S (AM6734) | 🟡 Development | [TI AM67A](https://www.ti.com/product/AM67A) |
| **Advantech ECU-1270-531A (2 GB)** | `modular-bsp-ecu1270-2g` | scarthgap | AM67x / J722S | 🧪 Preliminary | [Advantech TI README](vendors/advantech-europe/ti/README.md) |

The Advantech ECU-1270 is not a `meta-ti` machine. It is added by the Advantech overlay layer
[`meta-modular-bsp-ti`](https://github.com/Advantech-EECC/meta-modular-bsp-ti) (private GitHub
repository), which builds on `j722s-evm.conf` and is compatible with `scarthgap` only. Its preset
pins `meta-ti` and `meta-arago` to TI Processor SDK Linux 11.01.02.01. See the
[Advantech TI README](vendors/advantech-europe/ti/README.md).

### 2.7.1. Building Texas Instruments BSPs

```bash
# List available Texas Instruments BSPs
bsp list | grep -Ei 'am62|am64|j721e'

# Build the AM62x EVM on Scarthgap (Yocto 5.0 LTS)
bsp build am62xx-evm-scarthgap

# Build the J721e (TDA4VM) EVM on Kirkstone (Yocto 4.0 LTS)
bsp build j721e-evm-kirkstone

# Build the Advantech ECU-1270 (AM67x, Scarthgap; needs read access to the private overlay)
bsp build modular-bsp-ecu1270-2g-scarthgap
```
---

## 2.8. QEMU and Reference BSPs

In addition to hardware BSPs, the registry ships emulated QEMU targets. They require no hardware
and are the fastest way to validate the toolchain, a feature fragment, or a new Yocto release.

| Preset | Device | Framework | Releases | Notes |
|--------|--------|-----------|----------|-------|
| `poky-qemux86-64` | `qemux86-64` | Yocto | kirkstone, nanbield, mickledore, scarthgap, styhead, walnascar, whinlatter, wrynose, master | Poky reference build; widest release coverage in the registry |
| `poky-qemuarm64` | `qemuarm64` | Yocto | kirkstone, nanbield, mickledore, scarthgap, styhead, walnascar, whinlatter | Poky reference build for ARM64 |
| `poky-qemuarm-scarthgap` | `qemuarm` | Yocto | scarthgap | Poky reference build for ARM 32-bit |
| `poky-harden-qemux86-64-scarthgap` | `qemux86-64` | Yocto | scarthgap | Hardened Poky distro (`poky-harden`) with the `security` feature |
| `poky-qemux86-64-ros2` | `qemux86-64` | Yocto | ros2-humble-scarthgap | ROS 2 Humble on Scarthgap |
| `isar-qemuamd64` | `qemuamd64` | Isar | ubuntu-noble, ubuntu-jammy, debian-trixie | Debian-based build, see [§2.2](#22-isar-build-system-support) |
| `isar-qemuarm64` | `qemuarm64` | Isar | debian-trixie | Debian-based build, see [§2.2](#22-isar-build-system-support) |

### 2.8.1. Building QEMU BSPs

```bash
# List the emulated targets
bsp list | grep -E 'qemu|poky'

# Poky reference build on the latest release
bsp build poky-qemux86-64-wrynose

# Hardened Poky (the release is already part of the preset name)
bsp build poky-harden-qemux86-64-scarthgap

# ROS 2 Humble on Scarthgap
bsp build poky-qemux86-64-ros2-ros2-humble-scarthgap
```

Isar-built images can be booted with the helper script `isar/scripts/isar-runqemu.sh`; see the
[Isar scripts README](isar/scripts/README.md).

---

# 3. BSP Registry Manager

The BSP Registry Manager is provided by the [`bsp-registry-tools`](https://pypi.org/project/bsp-registry-tools/) Python package. It offers a command-line interface (`bsp`) for managing and building Yocto-based BSPs using the KAS build system. It features Docker container management, cached builds, and sophisticated configuration management for embedded Linux development.

## 3.1. Overview

The BSP Registry Manager supports:

- **BSP registry management** via YAML configuration files
- **Docker container building and management** for reproducible builds
- **KAS build system integration** for Yocto-based builds
- **Interactive shell access** to build environments
- **Comprehensive error handling** and configuration validation
- **Advanced cache management** for faster incremental builds
- **Environment variable configuration management** with expansion support
- **KAS configuration export** functionality

## 3.2. Installation

The BSP Registry Manager requires Python 3.8+ and is installed via pip. A virtual environment is recommended to avoid conflicts with system packages:

```bash
# Optional: create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install bsp-registry-tools
pip3 install bsp-registry-tools
```

## 3.3. Basic Usage

```bash
# List available BSPs in the registry
bsp list

# Checkout and validate a BSP configuration without building (fast)
bsp build <bsp_name> --checkout

# Build a specific BSP
bsp build <bsp_name>

# Enter interactive shell for a BSP
bsp shell <bsp_name>

# Export BSP configuration
bsp export <bsp_name>
```

## 3.4. Command Reference

| Command | Description | Example |
|---------|-------------|---------|
| `list` | List all available BSPs | `bsp list` |
| `tree` | Show all available BSPs as a tree | `bsp tree` |
| `build <bsp_name>` | Build a specific BSP | `bsp build modular-bsp-rsb3720-wrynose` |
| `build <bsp_name> --checkout` | Checkout and validate BSP configuration without building (fast) | `bsp build modular-bsp-rsb3720-wrynose --checkout` |
| `shell <bsp_name>` | Enter interactive shell | `bsp shell modular-bsp-rsb3720-wrynose` |
| `export <bsp_name>` | Export the resolved KAS configuration | `bsp export modular-bsp-rsb3720-wrynose` |
| `fetch <bsp_name>` | Fetch sources for a BSP | `bsp fetch modular-bsp-rsb3720-wrynose` |
| `containers` | List available containers | `bsp containers` |
| `flash <bsp_name>` | Flash a built image to a block device | `bsp flash modular-bsp-rsb3720-wrynose --target /dev/sdX` |
| `deploy <bsp_name>` | Upload build artifacts to cloud storage | `bsp deploy modular-bsp-rsb3720-wrynose` |
| `gather <bsp_name>` | Download build artifacts from cloud storage | `bsp gather modular-bsp-rsb3720-wrynose` |
| `scan <bsp_name>` | Scan built images for CVEs and generate an SBOM | `bsp scan modular-bsp-rsb3720-wrynose` |
| `test <bsp_name>` | Run tests using the LAVA backend | `bsp test modular-bsp-rsb3720-wrynose --backend lava` |
| `remotes` | Manage named remote registry sources | `bsp remotes` |

Global flags:

| Flag | Description |
|------|-------------|
| `--local` | Resolve fragments from the local working tree instead of the published registry. Use it when developing registry changes. |
| `--no-color` | Disable ANSI colour output. Recommended in CI; used by [`azure-pipelines.yml`](azure-pipelines.yml). |

`flash`, `deploy` and LAVA testing are driven by the corresponding top-level blocks in
`bsp-registry.yml` — see [docs/flash-deploy-lava.md](docs/flash-deploy-lava.md).

> **Preset names:** a preset declared with `releases: [a, b]` is addressed as `<name>-a` /
> `<name>-b`, while one declared with a singular `release:` is addressed by its bare name.
> `bsp list` always shows the expanded, usable names. See
> [docs/registry-model.md](docs/registry-model.md#3-presets-and-name-expansion).

### 3.4.1. Checkout and Validation

The `--checkout` flag provides a fast way to checkout and validate BSP configurations without performing time-consuming Docker builds and Yocto compilations. This follows the KAS command naming convention (`kas checkout`). It is particularly useful for:

- **CI/CD pipelines**: Quickly verify configuration validity before committing resources to a full build
- **Development iteration**: Test configuration changes without waiting for complete builds
- **Pre-build checks**: Ensure all required files and repositories are accessible before starting a build

**How it works:**

1. Validates BSP configuration files and dependencies
2. Skips Docker image build (uses native KAS installation)
3. Runs `kas checkout` to verify repository configurations
4. Validates that all required source repositories can be cloned
5. Confirms build configuration is valid without performing actual compilation

**Example:**

```bash
# Checkout and validate configuration for RSB3720 6G board
bsp build modular-bsp-rsb3720-6g-walnascar --checkout
```

---

# 4. HowTo Assemble BSPs

This chapter explains how to assemble modular BSPs using KAS configuration files. It provides step‑by‑step instructions for setting up prerequisites, selecting the right configuration, and running builds to generate reproducible BSP images tailored to specific hardware platforms.

## 4.1. Host System dependencies

The host system must provide essential tools and libraries required for building BSPs, including compilers, version control systems, and scripting environments. Ensuring these dependencies are installed and up to date guarantees a stable build process and consistent results across different development environments.

**Host system initial setup must include:**

* Python 3.x
  * Including python virtual environment module
* `pip` package manager is available
* Docker
* Git

The builds have been tested on the following host systems: `Ubuntu 22.04`, `Ubuntu 24.04`, `Ubuntu 26.04`

### 4.1.1. Setup Python virtual environment

It is recommended to install python based tools and packages in a separate python virtual environment, which could be created
using python virtualenv package.

```bash
python3 -m venv venv
```

To activate virtual environment use following command:

```bash
source venv/bin/activate
```

#### 4.1.1.1. Advanced Tools for Managing Multiple Python Environments

While venv and virtualenv cover most basic needs, advanced tools provide additional functionality for dependency management, reproducibility, and handling multiple Python versions.

* [pipenv](https://pipenv.pypa.io/en/latest/)
* [pyenv](https://github.com/pyenv/pyenv)
* [conda](https://docs.conda.io/projects/conda/en/stable/user-guide/install/index.html) 

#### 4.1.1.2. Install Python packages dependencies

Install the `bsp-registry-tools` package to get the `bsp` CLI tool:

```bash
pip3 install bsp-registry-tools
```

### 4.1.2. Setting up Docker engine

The BSP images build would run in a docker container, meaning host system should have docker installed.
If your host system is Ubuntu, check official docker installation guide at <https://docs.docker.com/engine/install/ubuntu/>.

To run docker from a non root user (which is required) please follow instructions from the official docker documentation
<https://docs.docker.com/engine/install/linux-postinstall/>. But, in most cases, one command have to be executed

```bash
sudo usermod -aG docker $USER
```

and reboot or re-login the system for the changes to take effect.

#### 4.1.2.1. Docker `buildx`

Docker `buildx` extends the standard Docker build command with advanced capabilities powered by BuildKit. It enables developers to build multi‑platform images, leverage efficient caching, and run builds in parallel, ensuring faster and more consistent results across diverse environments.

To download `buildx` binary for your host system use link below:
<https://github.com/docker/buildx?tab=readme-ov-file#manual-download>

## 4.2. Building BSP

Building a Board Support Package (BSP) combining Yocto, KAS, and Docker. Yocto provides the framework for creating custom Linux distributions tailored to specific hardware platforms. KAS simplifies the process by managing layered build configurations through YAML files, ensuring reproducibility and modularity. Docker adds portability by encapsulating the build environment, eliminating host system inconsistencies and making it easy to run builds across different machines.

Together, these tools enable developers to assemble BSP images in a consistent, automated, and scalable way. By defining configurations in KAS, leveraging Yocto recipes, and running builds inside Docker containers, teams can ensure reliable results while reducing setup complexity and dependency issues.

## 4.3. HowTo build a BSP using KAS

To assemble BSP images using KAS tool following commands can be used

```bash
# activate python virtual environment
source venv/bin/activate

# add proper KAS configuration variables to your environment
export KAS_CONTAINER_ENGINE=docker
export KAS_CONTAINER_IMAGE=advantech/bsp-registry/ubuntu-22.04/kas:5.5
export GITCONFIG_FILE=$HOME/.gitconfig
export DL_DIR=$HOME/cache/downloads/
export SSTATE_DIR=$HOME/cache/sstate/
 

# run the build
# kas build <path-to-kas-yaml-file>
kas build kas-configuration.yaml
```

### 4.3.1. Building a BSP image using KAS in a container

Define environment variables `KAS_CONTAINER_ENGINE` and `KAS_CONTAINER_IMAGE`. 

For example:

```bash
export KAS_CONTAINER_ENGINE=docker
export KAS_CONTAINER_IMAGE=advantech/bsp-registry/ubuntu-22.04/kas:5.5
```

Container image should have `kas` tool installed inside and use [scripts/kas/container-entrypoint](./scripts/kas/container-entrypoint) script. Check [Dockerfile.ubuntu](./Dockerfile.ubuntu) for reference.

To run build inside a docker container use `kas-container` tool

```bash
kas-container build kas-configuration.yaml
```

### 4.3.2. Bitbake development shell

Using pure `kas` it is possible to enter bitbake shell via command:

```bash
kas shell kas-configuration.yaml
```

or in a `docker` container using following command:

```bash
kas-container shell kas-configuration.yaml
```

## 4.4. HowTo build a BSP using Repo Tool

For users who prefer the traditional Yocto workflow using the `repo` tool and standard BitBake commands, we provide comprehensive documentation in a separate guide.

The repo-based workflow is ideal for:

* Developers familiar with standard Yocto Project workflows
* Integration with NXP i.MX reference documentation
* Projects requiring fine-grained control over layer management
* Direct use of BitBake without container abstraction

**📖 See the complete guide:** [Building Modular BSP using Repo Tool](BUILDING_WITH_REPO.md)

This guide covers:

* Installing and configuring the repo tool
* Downloading BSP sources from the [imx-manifest](https://github.com/Advantech-EECC/imx-manifest) repository
* Setting up the build environment
* Building images for Advantech boards (RSB3720, ROM2620, ROM5722, etc.)
* Troubleshooting common issues

---

# 5. Advanced Topics

This chapter provides overview of advanced topics working with KAS build configurations.

## 5.1. Export KAS configuration

kas tool can dump final configuration in standard output with `kas dump` command

```bash
kas dump kas-configuration-file.yaml > final.yaml
```

For details check https://kas.readthedocs.io/en/latest/userguide/plugins.html#module-kas.plugins.dump

`final.yaml` would contain all the included `yaml` configuration files and can be reused later.

## 5.2. Lock KAS configuration

Similar to `kas dump` there is a `kas lock` command, it would generate a yaml file with all layer revisions. 
For detailed overview check official kas documentation https://kas.readthedocs.io/en/latest/userguide/plugins.html#module-kas.plugins.lock

## 5.3. Reusing BSP Registry configurations

It is possible to include BSP registry YAML configurations in your images (provided your project
uses kas to assemble OS images).

To extend an existing BSP with a custom Yocto layer create a following kas config. The included
file is a KAS configuration exported from the registry (see
[§5.1](#51-export-kas-configuration) — for example
`bsp export modular-bsp-rsb3720-6g-whinlatter`) and committed to the referenced repository; it is
not shipped by this repository itself:

```yaml
header:
  version: 19
  includes:
    - repo: bsp-registry
      file: adv-mbsp-oenxp-whinlatter-rsb3720-6g.yaml

repos:
  this:
    layers:
      meta-custom:

  bsp-registry:
    url: "https://github.com/Advantech-EECC/bsp-registry"
    branch: "main"
    layers:
      .: "disabled"
```

where `meta-custom` repository structure looks like:

```bash
(venv) ➜  meta-custom
.
├── .config.yaml
└── meta-custom
    ├── conf
    │   └── layer.conf
    └── recipes-core
        └── imx-image-%.bbappend
```

where `imx-image-%.bbappend` recipes contains:

```bitbake
CORE_IMAGE_EXTRA_INSTALL += "mpv"
LICENSE_FLAGS_ACCEPTED += "commercial"
```

and layer configuration:

```bitbake
# We have a conf and classes directory, add to BBPATH
BBPATH .= ":${LAYERDIR}"

# We have recipes-* directories, add to BBFILES
BBFILES += "${LAYERDIR}/recipes-*/*/*.bb \
            ${LAYERDIR}/recipes-*/*/*.bbappend"

BBFILE_COLLECTIONS += "custom"
BBFILE_PATTERN_custom = "^${LAYERDIR}/"
BBFILE_PRIORITY_custom = "10"
LAYERVERSION_custom = "0.1"
LAYERSERIES_COMPAT_custom = "wrynose"
LAYERDEPENDS_custom = "eecc-nxp"
```

## 5.4. Testing layer branches with overlays

The registry pins every layer to a release branch (or commit). Layer branches under review are never
referenced by the registry; select them at build time with a named bsp overlay instead. An overlay
overrides the URL, branch, tag or commit of a kas repo for every `bsp` command run with
`--overlay <name>`, without editing the registry. Overlays are stored in `~/.config/bsp/overlays.yaml`.

```bash
# Build a preset with a layer from a branch of another repository (e.g. a fork)
bsp overlay add <name> \
  --repo "<kas-repo>=https://github.com/<user>/<kas-repo>.git@<branch>"
bsp --overlay <name> build <preset>

# Other specs: '<kas-repo>@<branch>' keeps the URL, '@tag:<tag>' or '@commit:<sha>' select a revision
bsp overlay set-repo <name> <kas-repo>@commit:<sha>
# Use a local checkout of the layer
bsp overlay set-path <name> <kas-repo>=~/src/<kas-repo>

bsp overlay list -v           # list overlays
bsp overlay show <name>       # show its overrides
bsp overlay rm <name>         # remove it
```

`<kas-repo>` is the key under `repos:` in the registry's kas files, e.g. `meta-modular-bsp-rockchip`.
For example, to build the RSB-4810 with a feature branch of `meta-modular-bsp-rockchip`:

```bash
bsp overlay add rsb4810-feature --repo "meta-modular-bsp-rockchip@<branch>"
bsp --overlay rsb4810-feature build modular-bsp-rsb4810-wrynose
```

kas does not re-fetch a branch that already exists in the build's checkout
(`<build>/overlays/layers/<kas-repo>`). After the branch is force-pushed, delete that directory or
reset it to the remote branch, otherwise the build keeps using the old revision.

---

# 6. Patches

The BSP registry uses patches to fix build issues, add hardware support, and ensure compatibility across different Yocto releases. Patches are organized by vendor and Yocto version to maintain stability and reproducibility.

The repository contains **26 patches** organized into:

* **NXP vendor patches** (21 patches): Address build failures, dependency corrections, and hardware-specific configurations for NXP i.MX platforms across Kirkstone, Mickledore, Scarthgap, Styhead, Walnascar, Whinlatter and Wrynose
* **OTA feature patches** (3 patches): Enable OSTree-based over-the-air updates for the Styhead, Walnascar and Wrynose releases
* **MediaTek vendor patches** (2 patches): Fix recipe and git checkout issues specific to the MediaTek Rity Scarthgap BSP

All patches are documented with:

* Purpose and rationale
* Affected layers and recipes
* Yocto release compatibility

For detailed information about each patch, including what they fix and which components they affect, see the **[Patches Documentation](patches/README.md)**.

---

# 7. Links

## 7.1. In This Repository

* [Documentation index](docs/README.md) - Entry point for all long-form documentation
* [Registry data model](docs/registry-model.md) - Structure of `bsp-registry.yml` and preset name expansion
* [Adding a board](docs/adding-a-board.md) - Checklist for onboarding new hardware
* [Feature catalogue](docs/features.md) - Registered, preview and vendor-bundled feature fragments
* [Flash, deploy and LAVA](docs/flash-deploy-lava.md) - Post-build workflows and container environments
* [Secure boot](docs/secure-boot.md) - NXP HAB/AHAB image signing
* [Patches](patches/README.md) - Inventory of downstream patches
* [Isar builds](isar/README.md) - Debian-based images
* [Contributing](CONTRIBUTING.md) - Repository layout, local checks and CI
* [Building Modular BSP using Repo Tool](BUILDING_WITH_REPO.md) - Alternative build method using Google's repo tool

## 7.2. External

* [KAS Container](https://kas.readthedocs.io/en/latest/userguide/kas-container.html)
* [KAS](https://kas.readthedocs.io/en/latest/intro.html)
* [Yocto Project](https://docs.yoctoproject.org/)
* [Isar](https://github.com/ilbers/isar)
* [LAVA](https://www.lavasoftware.org/)
