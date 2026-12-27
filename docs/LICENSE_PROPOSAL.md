# License decision record

Status: **approved by the owner and applied** as GPL-3.0-or-later. `LICENSE` holds the official GPL-3.0 text, copied from a local copy of the license file. Copyright holder: "MeshForge contributors". Published as part of the 0.1.0 beta pre-release.

The sections below are the original proposal, kept for the record.

## Recommendation: GPL-3.0-or-later

- The manifest already declares `SPDX:GPL-3.0-or-later`.
- Blender itself is distributed under GPL-2.0-or-later. Blender's add-on and extension ecosystem is GPL-compatible, so a GPL-family license avoids surprises for users and for Blender's own extension review.
- Runtime dependencies are only Python standard library and `bpy`. No third-party code is bundled, so no third-party notices are needed today.
- Copyleft means modified redistributions must stay open. This matches the "open-source ready, no lock-in" goal.

## Alternatives (if you prefer a permissive license)

| License | Blender compatible | Effect |
|---|---|---|
| GPL-3.0-or-later (recommended) | Yes | Derivatives must stay GPL |
| MIT | Yes | Anyone may embed in closed tools |
| Apache-2.0 | Yes, with GPLv3 caveats for combining | Patent grant; more text |

Choosing a permissive license is a legitimate owner decision. It does not change the safety design.

## Before applying

1. Owner approves one license.
2. The full license text is added as `LICENSE` (copied from the official source, not retyped).
3. Copyright line set in `LICENSE` and file headers (owner's chosen name or "MeshForge contributors").
4. Manifest `license` field kept in sync.

## Not decided here

- Trademark or name clearance for "MeshForge" (search not performed; check before any public launch).
- Contributor license agreement (not needed for GPL; decide if relicensing may be needed later).
