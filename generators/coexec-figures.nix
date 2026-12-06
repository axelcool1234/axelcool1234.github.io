# Builds the CoExec slide deck from source, at site build time.
#
# The alternative was committing ~20 MB of MP4 into a repo whose entire history
# is 1.4 MB. Instead src/figures/coexec/ holds the manim scenes, the matplotlib
# scripts, and ~76 KB of JSON distilled from the scheduler debug logs (which are
# 237 MB and could never live here), and this derivation turns them into a deck.
#
# It also sidesteps a limitation of the page generator: lib.renderEntries copies
# entry assets with `writeTextDir (readFile ...)`, and readFile refuses binary
# files outright. Media produced by a derivation lands in $out directly and never
# goes near readFile, which is why the deck is built rather than checked in.
{ pkgs }:
let
  manim = import ./manim-deck.nix { inherit pkgs; };

  # Matplotlib figures, rendered before the scenes that embed them. They disagree
  # on how the output path is passed: the two that can also draw a static chart
  # take it after --animate, the rest after -o.
  plots = [
    { script = "plot-budget.py"; args = "--data budget-f16.json"; out = "-o"; name = "budget-f16"; }
    { script = "plot-budget.py"; args = "--data budget-canonical.json"; out = "-o"; name = "budget-canonical"; }
    { script = "plot-lifelines.py"; args = "--data lifelines-f16.json"; out = "--animate"; name = "lifelines-f16"; }
    { script = "plot-lifelines.py"; args = "--data lifelines-canonical.json"; out = "--animate"; name = "lifelines-canonical"; }
    { script = "plot-drains.py"; args = "--data drains.json"; out = "--animate"; name = "drains"; }
    { script = "plot-results.py"; args = ""; out = "-o"; name = "results"; }
  ];

  # Deck order. The budget derivation sits between the four DAG edits and the
  # animation that follows, because that animation displays the W[] gates the
  # budget produces -- they arrive unexplained otherwise.
  sceneOrder = [
    { file = "slides_readyqueue.py"; scene = "ReadyQueueSlides"; }
    { file = "slides_tooearly.py"; scene = "TooEarlySlides"; }
    { file = "slides_dagedits.py"; scene = "DagEditsSlides"; }
    { file = "figures_slides.py"; scene = "BudgetSlides"; }
    { file = "slides_dagedges.py"; scene = "DagEdgesSlides"; }
    { file = "figures_slides.py"; scene = "ResultSlides"; }
  ];

  renderPlots = pkgs.lib.concatMapStringsSep "\n" (p: ''
    python3 ${p.script} ${p.args} --dark ${p.out} "fig/${p.name}.mp4"
  '') plots;

  renderScenes = pkgs.lib.concatMapStringsSep "\n" (s: ''
    manim-slides render -qm --media_dir ./media ${s.file} ${s.scene}
  '') sceneOrder;

  sceneList = pkgs.lib.concatMapStringsSep " " (s: s.scene) sceneOrder;
in
pkgs.runCommand "coexec-figures"
{
  inherit (manim) nativeBuildInputs;
} ''
  set -euo pipefail

  # manim and matplotlib both want somewhere to scribble; the store is read-only.
  export HOME=$TMPDIR
  export XDG_CACHE_HOME=$TMPDIR/cache
  export MPLCONFIGDIR=$TMPDIR/mpl

  ${manim.fontConfig}

  cp -r ${../src/figures/coexec}/. .
  chmod -R u+w .
  export FIGURE_DATA=$PWD/data
  export PYTHONPATH=$PWD

  mkdir -p fig
  ${renderPlots}
  ${renderScenes}

  dest="$out/presentations/coexec-scheduler"
  mkdir -p "$dest"

  ${manim.renderHtml sceneList}
''
