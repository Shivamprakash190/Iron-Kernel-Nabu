#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Nabu ESD IRQ enable guard, adapted from utziacre/android_kernel_xiaomi_nabu
# donor dsi_panel.c blob ddc8a47a48612bd583ed3edceed3b3d343d9de85.
# Preserve LCD ESD handler and normal disable path.
import argparse
from pathlib import Path
OLD = "\t\t\t\tdesc = irq_to_desc(esd_config->esd_err_irq);\n\t\t\t\tif (!irq_settings_is_level(desc))\n\t\t\t\t\tdesc->istate &= ~IRQS_PENDING;\n\t\t\t\tenable_irq(esd_config->esd_err_irq);\n\t\t\t\tpr_info(\"panel esd irq is enable\\n\");"
NEW = "\t\t\t\tdesc = irq_to_desc(esd_config->esd_err_irq);\n\t\t\t\t/*\n\t\t\t\t * request_threaded_irq() normally starts the IRQ.\n\t\t\t\t * An initial bridge enable must not enable it twice.\n\t\t\t\t */\n\t\t\t\tif (desc && irqd_irq_disabled(&desc->irq_data)) {\n\t\t\t\t\tif (!irq_settings_is_level(desc))\n\t\t\t\t\t\tdesc->istate &= ~IRQS_PENDING;\n\t\t\t\t\tenable_irq(esd_config->esd_err_irq);\n\t\t\t\t\tpr_info(\"panel esd irq is enable\\n\");\n\t\t\t\t}"
PATH = "drivers/gpu/drm/msm/dsi-staging/dsi_panel.c"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    f = args.root / PATH
    s = f.read_text()
    if s.count(OLD) != 1 or NEW in s:
        raise SystemExit("Unexpected/already patched ESD IRQ context")
    if not args.check:
        f.write_text(s.replace(OLD, NEW, 1))
    print("E12: one guarded panel ESD IRQ enable backport" + (" checked" if args.check else " applied"))

if __name__ == "__main__":
    main()
