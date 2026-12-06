{ pkgs }:
let
  manim = import ./manim-deck.nix { inherit pkgs; };
  scenes = "DominanceOpeningSlides DominanceDefinitionsSlides";
  appendix = "DominanceAppendixSlides";
  rendered = pkgs.runCommand "propositional-dominance-deck"
  {
    inherit (manim) nativeBuildInputs;
  } ''
    set -euo pipefail

    ${manim.prepare}

    cp ${../src/figures/propositional-dominance/slides.py} slides.py
    cp ${../src/figures/propositional-dominance/appendix.py} appendix.py
    cp ${../src/figures/propositional-dominance/definitions.lean} definitions.lean
    # Render the graph and text directly at 4K for fullscreen playback.
    manim-slides render -qk --fps 30 --media_dir ./media slides.py ${scenes}
    manim-slides render -qk --fps 30 --media_dir ./media appendix.py ${appendix}

    dest="$out/presentations/propositional-dominance"
    mkdir -p "$dest"
    ${manim.renderHtml "${scenes} ${appendix}"}

    python3 ${./accessible-deck.py} "$dest/deck.html" accessible.html \
      "Propositional Dominance in VeIR"
    mv accessible.html "$dest/deck.html"
  '';
in
pkgs.runCommand "propositional-dominance-web-deck" { nativeBuildInputs = [ pkgs.python3 ]; } ''
  mkdir -p "$out"
  cp -r ${rendered}/presentations "$out/"
  deck="$out/presentations/propositional-dominance/deck.html"
  chmod u+w "$deck"
  python3 - "$deck" <<'PY'
  from pathlib import Path
  import sys

  deck = Path(sys.argv[1])
  html = deck.read_text()
  anchor = "// Override SPACE to play / pause the video"
  if html.count(anchor) != 1:
      raise ValueError("Expected the Manim Slides keyboard handler")
  html = html.replace(anchor, """// Release decoded 4K frames for backgrounds outside Reveal's view distance.
        Reveal.on('slidechanged', () => {
          const current = Reveal.getIndices().h;
          const distance = Reveal.getConfig().viewDistance;
          Reveal.getSlides().forEach((slide, index) => {
            if (Math.abs(index - current) <= distance) return;
            const video = slide.slideBackgroundContentElement?.querySelector('video');
            if (!video) return;
            video.pause();
            video.removeAttribute('src');
            video.replaceChildren();
            video.load();
            video.remove();
            // Reveal will load this background again when the presenter returns.
            slide.slideBackgroundElement.removeAttribute('data-loaded');
          });
        });

        """ + anchor)
  deck.write_text(html)
  PY
''
