# Phalanx — Active Implementation Log

Rolling notes on in-flight work. See `ROADMAP.md` for the stable plan.
When a roadmap item ships, collapse its notes here into a one-liner under
ROADMAP's "Recently shipped" and clear the relevant block below.

---

## Current focus

**v2 observability, finished (2026-10-04).** Every open v2 roadmap item has shipped or
been dropped with a reason, following OTel semantic conventions v1.44:

- `fl.round.duration` (`s`) and `fl.message.size` (`By`) histograms; the duration is the
  round span's own, or the strategy's clock when the span is unsampled (#119).
- `compose.yaml`: Jaeger 2.21 for traces and the Aspire Dashboard for traces and metrics,
  pinned by digest; `OTEL_METRICS_EXPORTER=none` keeps metrics off Jaeger (#120).
- Failures: each failed or missing reply is an `fl.client.failure` event with `error.type`,
  matched to its message by id, since a SuperLink-made reply names the SuperLink as its
  source. Node ids are uint64, so `fl.node.id` is a string: OTLP cannot encode half of
  them as int64. A round that tolerated its failures stays unset.
- The GenAI evaluation event is dropped: it is for GenAI output, not classifier accuracy.

Live checks that unit tests cannot make: a run exporting to Jaeger returned each round's
client spans as children of its round span, and a run whose clients all raised produced
three `client_app_exception` events with real node ids above int64 and a `no_client_updates`
round.

**Poisoning and robust aggregation (#115).** `experiments/financial_poisoning/` holds the
54-run sweep; its committed runs come from tag `financial-poisoning-2026-09-24`, and its
README lists how a rerun on current code differs. Client seeds now come from numpy's
`SeedSequence` with a role tag (#118).

**Worktrees and the local SuperLink.** A SuperLink started by `flwr run` in one worktree
keeps that worktree's venv and cwd for every later run, from any worktree. Stop it
(`flower-superexec`, `flower-superlink`) before switching, and read a run's verdict from
`Received N results and 0 failures`: `flwr run` exits 0 when every client fails.

**Toolchain (2026-12-18).** ty is pinned to one minor (`>=1.5,<1.6`), since ty minors may add
errors. CI installs uv 0.14.0 through setup-uv v10.4.2 and syncs with `--locked`, the test
matrix too: `uv sync --locked --all-extras --python 3.13` installs torch 2.14.0+cpu. `[tool.uv] required-version`
is `>=0.13.2`, ty 1.4's uv floor.

**flwr 1.42 (2026-10-29).** No app-code changes. 1.42 requires `uv>=0.13.5` and
`certifi>=2026.10.19` after the emSign CA compromise, which clears the `uv` alert (#23,
PYSEC-2026-4321) and retires the `UV_SYSTEM_CERTS` stopgap; 1.40 moved `cryptography` to 50,
which clears its 4 audit ignores. CI's uv pin moves to 0.13.6, which writes lock revision 5.

**flwr 1.39 (2026-10-02).** No app-code changes. Since 1.38 (flwrlabs/flower#8175) an
instruction `Message` reads `TaskIdentity.run_id`, which the runtime sets and a unit test
does not; `tests/test_server.py` sets it with an autouse fixture, as flwr's own tests do.
Since 1.37 the CLI reaches the local SuperLink over HTTP: it probes `/health` on 39091
(`FLWR_LOCAL_SUPERLINK_HTTP_API_PORT`); 39093 (`FLWR_LOCAL_CONTROL_API_PORT`) is the gRPC
Control API, now off by default. An isolated run sets `FLWR_HOME` and both.

---

## Background

The corpus and measurement apparatus moved to
[`ajbarea/sphragis`](https://github.com/ajbarea/sphragis) on 2026-09-13; see ROADMAP's
`corpus` section for why. Open roadmap items here are the v2 observability and v3 breadth
lines.

---

## Shipped: an asymmetric hero (2026-09-20)

The landing page centres its copy because the artwork is square and symmetric, which
leaves nowhere clean to set a left-aligned column. The legibility fix (2026-09-20)
made the copy readable over it, but a veil dense enough to carry text is also dense
enough to dim the art it covers. The sister sites that read best (periplus, ariadne)
put the copy left and the art right, on deliberately empty ground.

Replacing the art is what unblocks that layout. Regenerating it needs three files,
not one:

| file | was | is | used by |
|---|---|---|---|
| `docs/assets/phalanx-hero.jpg` | `.png`, 1678x1641, 3.6MB | 2400x1309, 349KB | dark scheme, `extra.css` |
| `docs/assets/phalanx-hero-light.jpg` | `.png`, 734x740, 685KB | 2400x1309, 383KB | light scheme, `extra.css` |
| `docs/assets/phalanx-og.jpg` | `.png`, 1200x630, 784KB | 1200x630, 114KB | social card, `overrides/main.html` |

All three are JPEG now. The brief called for PNG on the card, on the grounds that
JPEG ringing shows on letterforms; measured against the PNG at q92 the text regions
differ by at most 21/255 with under 0.5% of pixels past a delta of 8, which is not
visible, and the card is 6.6x smaller. `README.md` points at the dark hero too.

The aspect ratio is the load-bearing part. `background: ... / contain` on a square
image letterboxes it in a wide viewport, and a square frame cannot hold an empty
left third, so a 1:1 source forecloses the layout no matter what is drawn in it.

### Prompt

> Isometric view of a dark field of many small identical compute nodes arranged in
> loose phalanx formation, each emitting a thin luminous telemetry trace; the traces
> converge rightward and braid into a single ribbon of light. Deep slate-teal base,
> emission only in cyan and violet. The left third of the frame falls off to
> near-black empty space with no detail. Cinematic depth of field, subtle volumetric
> haze. No shields, no crests, no heraldry, no faces, no symmetry, no text.

For the light variant, the same scene on a pale ground: near-white empty left third,
the nodes and traces in the same cyan and violet at higher saturation so they hold
against the paler field.

Two things the prompt is deliberately steering away from. The current art reads as
heraldry rather than as *many clients, telemetry, aggregation*, which is what the
system does; and its symmetry is what forces the centred type. The palette stays on
the existing `--intefl-teal` / `--intefl-purple` tokens so the page does not have to
be recoloured around a new image.

### The OG card is branded for the wrong project

`docs/assets/phalanx-og.png` reads **InteFL — Federated learning, under fire —
10 strategies · 6 attacks · Byzantine-robust**, over a shield wall, with
`github.com/ajbarea/phalanx-fl` beneath it. So every unfurl of a Phalanx link in
Slack, LinkedIn or X has been showing IntelliFL's name and IntelliFL's claims. Those
are deliberately separate projects, and none of those three figures describes this
one, whose line is *federated learning on the latest Flower, with
OpenTelemetry-native observability*.

Burning the wordmark and tagline into the card is correct and stays — the text a
platform renders beside an unfurl varies, and several render none, so a card that
carries its own is the 2026 convention (`research(2026-09)`). What has to change is
which project it names.

Text renders unreliably in an image model, so the card is two steps: generate the
field, then set the type over it.

**Art, 1200x630:**

> Isometric dark field, a shallow arc of twelve to sixteen large identical compute
> nodes seen from slightly above, each emitting one thin luminous telemetry trace;
> the traces rise and converge toward a single bright point off the upper right.
> Deep slate-teal base, emission only in cyan and violet. Lower two thirds carry the
> nodes; upper third falls off to near-black for type. Cinematic depth of field,
> subtle volumetric haze. No shields, no crests, no heraldry, no faces, no text.

Fewer and larger nodes than the hero, because the card renders around 500px wide in
a feed and the hero's many-small-nodes field turns to mush at that size. One focal
point, high contrast, and the same cyan/violet emission so the card and the site
read as one thing.

**Type, composited after:**

- `Phalanx` as the wordmark, in the site's own face, optically centred in the upper
  third
- `Federated learning on the latest Flower, with OpenTelemetry-native observability`
  beneath it, one line if it fits at legible size, otherwise two
- `github.com/ajbarea/phalanx-fl` small, lower right
- Keep all of it inside a centre safe area, roughly 60px in from every edge, since
  platforms crop the margins differently

Export PNG, not JPEG: this is graphics with text, where JPEG ringing shows on the
letterforms.

### When the asset lands

`extra.css` needs the hero switched from `center 48px / contain` to a right-anchored
`cover`, the flex container from `align-items: center` to `flex-start`, and the copy
column capped near `min(34rem, 42%)` with a scrim measured from that column's edge
rather than from a share of the viewport — the mistake that made ariadne's hero
unreadable, fixed there in ariadne#46.

---

## Open bugs & findings

### ray: overridden past flwr's pin (2026-12-18, #147; cryptography cleared 2026-10-29)

`ray` is transitive through `flwr[simulation]`, which pins it exactly in every release
(2.55.1 in the locked 1.42.0, 2.56.0 in 1.44 to 1.47.0). CVE-2026-126195 (fixed in 2.57.0)
failed the required Security Audit, and no flwr release reaches the fix, so Dependabot's
ray update cannot resolve. `[tool.uv] override-dependencies` now locks ray 2.57.x with
flwr's markers; drop it once flwr allows ray>=2.57.

This reverses the earlier "not doing" (override past a framework's equality pin risks
breaking simulation). The risk was tested: `make smoke` completed on ray 2.57.2. The move
off 2.55.1 also fixes GHSA-hhrp-gw25-jr43, so `make audit` no longer ignores it. The 4
`cryptography` alerts cleared when flwr 1.40 moved to `cryptography` 50.
