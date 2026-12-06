"""Opening question and propositional dominance definitions for the VeIR talk."""

from itertools import pairwise
from pathlib import Path
from textwrap import wrap

import numpy as np
from manim import (
    Code, Create, DOWN, FadeIn, FadeOut, LEFT, LaggedStart, MarkupText,
    Polygon, RIGHT, ReplacementTransform, RoundedRectangle, Succession,
    SurroundingRectangle, Text, UL, VGroup, VMobject, config,
)
from manim_slides import Slide

BACKGROUND = "#090e16"
PANEL = "#121b2a"
TEXT = "#edf4ff"
MUTED = "#a4b1c6"
EDGE = "#63758f"
DEFINITION = "#89e5d2"
FAST = "#78d9ff"
BYPASS = "#ffab92"
DOMINATED = "#c7aeff"
MONO = "DejaVu Sans Mono"
config.background_color = BACKGROUND

BLOCK_WIDTH = 150
BLOCK_HEIGHT = 46
BLOCKS = {
    "entry":      (823, 68),
    "dispatch":   (823, 137),
    "fast":       (614, 214),
    "fallback":   (1054, 214),
    "init":       (614, 294),
    "slow":       (994, 294),
    "abort":      (1174, 294),
    "loop.hdr":   (774, 376),
    "loop.body":  (569, 376),
    "loop.latch": (569, 464),
    "join":       (904, 456),
    "commit":     (784, 541),
    "cleanup":    (1026, 541),
    "exit":       (904, 609),
    "dead":       (1174, 609),
}
SUCCESSORS = {
    ("entry", "dispatch"): (),
    ("dispatch", "fast"): (),
    ("dispatch", "fallback"): (),
    ("fast", "init"): (),
    ("fallback", "slow"): (),
    ("fallback", "abort"): (),
    ("init", "loop.hdr"): (),
    ("loop.hdr", "loop.body"): (),
    ("loop.body", "loop.latch"): (),
    ("loop.latch", "loop.hdr"): ((749, 464), (774, 429)),
    ("loop.hdr", "join"): (),
    ("slow", "join"): (),
    ("join", "commit"): (),
    ("join", "cleanup"): (),
    ("commit", "exit"): (),
    ("cleanup", "exit"): (),
    ("dead", "exit"): (),
}

# Use tighter columns beside the Lean listings so the graph can scale up.
DEFINITION_COLUMNS = {
    "entry": 838, "dispatch": 838, "fast": 690, "fallback": 1000,
    "init": 690, "slow": 908, "abort": 1083, "loop.hdr": 839,
    "loop.body": 661, "loop.latch": 661, "join": 897, "commit": 807,
    "cleanup": 982, "exit": 897, "dead": 1083,
}
DEFINITION_BLOCKS = {name: (DEFINITION_COLUMNS[name], y) for name, (_, y) in BLOCKS.items()}
DEFINITION_TURNS = {
    **SUCCESSORS,
    ("loop.latch", "loop.hdr"): ((803, 464), (803, 418), (839, 418)),
    ("slow", "join"): ((949, 343), (949, 415)),
}

FAST_PATH = ("entry", "dispatch", "fast", "init", "loop.hdr", "join")
BYPASS_PATH = ("entry", "dispatch", "fallback", "slow", "join")
NAMED_BLOCKS = {"entry", "join", "exit", "abort"}


def reverse_postorder_numbers():
    successors = {block: [] for block in BLOCKS}
    for source, target in SUCCESSORS:
        successors[source].append(target)

    seen = set()
    postorder = []

    def visit(block):
        if block in seen:
            return
        seen.add(block)
        # VeIR pushes successors in order and visits the last one first.
        for successor in reversed(successors[block]):
            visit(successor)
        postorder.append(block)

    visit("entry")
    return {block: index for index, block in enumerate(reversed(postorder))}


RPO_NUMBERS = reverse_postorder_numbers()


def point(x, y):
    """Map coordinates from a 1280 × 720 layout into the Manim frame."""
    return np.array([(x - 640) / 90, (360 - y) / 90, 0])


def block_box(name, color, stroke_width=1.5, fill_opacity=0, *, positions=BLOCKS):
    return RoundedRectangle(
        width=BLOCK_WIDTH / 90,
        height=BLOCK_HEIGHT / 90,
        corner_radius=6 / 90,
        stroke_color=color,
        stroke_width=stroke_width,
        fill_color=PANEL,
        fill_opacity=fill_opacity,
    ).move_to(point(*positions[name]))


def block(name, *, accent_values, positions):
    detail = {"init": "%x = …", "join": "use %x"}.get(name)
    box = block_box(
        name, DEFINITION if detail and accent_values else EDGE, fill_opacity=1, positions=positions,
    )
    number = RPO_NUMBERS.get(name)
    if number is None:
        label_text = name
    else:
        label_text = f"{name} ({number})" if name in NAMED_BLOCKS else str(number)
    label = Text(label_text, font=MONO, font_size=16, color=MUTED if number is None else TEXT)
    if detail:
        detail_color = DEFINITION if accent_values else MUTED
        label = VGroup(label, Text(detail, font=MONO, font_size=14, color=detail_color))
        label.arrange(DOWN, buff=0.04)
    return VGroup(box, label.move_to(box)).set_z_index(2)


def port(center, toward):
    x, y = center
    dx, dy = toward[0] - x, toward[1] - y
    scale = 1 / max(2 * abs(dx) / BLOCK_WIDTH, 2 * abs(dy) / BLOCK_HEIGHT)
    return x + dx * scale, y + dy * scale


def connector(edge, color, width, *, positions=BLOCKS, turns=SUCCESSORS):
    source, target = (positions[name] for name in edge)
    route = (source, *turns[edge], target)
    start = port(source, route[1])
    end = port(target, route[-2])
    points = [point(*xy) for xy in (start, *route[1:-1], end)]
    tip = points[-1]
    direction = tip - points[-2]
    direction /= np.linalg.norm(direction)
    normal = np.array([-direction[1], direction[0], 0])
    base = tip - 10 / 90 * direction
    shaft = VMobject(stroke_color=color, stroke_width=width)
    shaft.set_points_as_corners([*points[:-1], base])
    head = Polygon(
        tip, base + 5 / 90 * normal, base - 5 / 90 * normal,
        stroke_width=0, fill_color=color, fill_opacity=1,
    )
    return VGroup(shaft, head)


def control_flow_graph(*, accent_values=False, positions=BLOCKS, turns=SUCCESSORS):
    return VGroup(
        *(connector(edge, EDGE, width=1.8, positions=positions, turns=turns) for edge in SUCCESSORS),
        *(block(name, accent_values=accent_values, positions=positions) for name in BLOCKS),
    )


class DominanceOpeningSlides(Slide):
    skip_reversing = True  # The Reveal export plays the forward clips.

    def trace(self, path, color):
        first = block_box(path[0], color, stroke_width=3).set_z_index(3)
        self.play(FadeIn(first), run_time=0.15)
        highlights = [first]
        for source, target in pairwise(path):
            shaft, head = connector((source, target), color, width=4).set_z_index(1)
            outline = block_box(target, color, stroke_width=3).set_z_index(3)
            self.play(Create(shaft), run_time=0.22)
            self.play(FadeIn(head), FadeIn(outline), run_time=0.10)
            highlights.extend((shaft, head, outline))
        return highlights

    def construct(self):
        question = MarkupText(
            f'Can <span font_family="{MONO}">join</span>\n'
            f'use <span font_family="{MONO}" foreground="{DEFINITION}">%x</span>?',
            font="DejaVu Sans", weight="BOLD", font_size=48, color=TEXT,
        ).move_to(point(57, 194), aligned_edge=UL)
        self.add(question, control_flow_graph(accent_values=True))
        self.wait(0.3)
        self.next_slide()

        fast = self.trace(FAST_PATH, FAST)
        self.wait(0.6)
        self.next_slide()

        self.play(*(FadeOut(mobject) for mobject in fast), run_time=0.25)
        self.trace(BYPASS_PATH, BYPASS)
        self.wait(0.6)


class LeanListing(Code):
    def __init__(self, source):
        # Soft-wrap the display while keeping each highlight tied to the source line.
        self.line_starts = []
        rows = []
        columns = 68
        for line in source.splitlines():
            self.line_starts.append(len(rows))
            binder = line.rfind(" (", 0, columns + 1)
            if len(line) > columns and " ∨ " in line:
                first, second = line.split(" ∨ ", 1)
                rows.extend((first + " ∨", "    " + second))
            elif len(line) > columns and binder > 0 and len(line) - binder + 3 <= columns:
                rows.extend((line[:binder], "    " + line[binder + 1:]))
            else:
                rows.extend(wrap(line, width=columns, subsequent_indent="    ", break_long_words=False))
        self.line_starts.append(len(rows))
        super().__init__(
            code_string="\n".join(rows),
            language="lean4",
            formatter_style="github-dark",
            add_line_numbers=False,
            background_config={"fill_color": PANEL, "stroke_color": EDGE, "buff": 0.19},
            paragraph_config={"font": MONO, "font_size": 18, "line_spacing": 0.8},
        )
        self.scale(min(1, (663 / 90) / self.width)).move_to(point(49, 104), aligned_edge=UL)
        self.background.set_z_index(1)
        self.code_lines.set_z_index(3)

    def focus(self, first, last, color, row=None):
        start, end = self.line_starts[first - 1], self.line_starts[last]
        if row is not None:
            start += row
            end = start + 1
        lines = self.code_lines[start:end]
        top = lines.get_top()[1] + 0.055
        bottom = lines.get_bottom()[1] - 0.055
        # Leave a gap between adjacent bands even when one line has taller glyphs.
        if start:
            previous = self.code_lines[start - 1]
            top = min(top, (previous.get_center()[1] + lines[0].get_center()[1]) / 2 - 0.015)
        if end < len(self.code_lines):
            following = self.code_lines[end]
            bottom = max(bottom, (following.get_center()[1] + lines[-1].get_center()[1]) / 2 + 0.015)
        return RoundedRectangle(
            width=self.background.width - 0.12,
            height=top - bottom,
            corner_radius=0.04,
            stroke_width=0,
            fill_color=color,
            fill_opacity=0.22,
        ).move_to([self.background.get_center()[0], (top + bottom) / 2, 0]).set_z_index(2)


def place_cfg(mobject):
    origin = point(874, 339)
    return mobject.scale(0.93, about_point=origin).shift(point(991, 371) - origin)


def mark_block(name, color):
    outline = block_box(name, color, stroke_width=4, positions=DEFINITION_BLOCKS)
    return place_cfg(outline).set_z_index(4)


def mark_region(graph, color):
    return SurroundingRectangle(
        graph, buff=0.06, corner_radius=0.1, stroke_width=3, color=color,
    ).set_z_index(4)


def mark_edge(edge, color):
    arrow = connector(edge, color, width=5, positions=DEFINITION_BLOCKS, turns=DEFINITION_TURNS)
    return place_cfg(arrow).set_z_index(4)


def path_marks(path, color, *, start_color=None):
    marks = [mark_block(path[0], start_color or color)]
    for previous, following in pairwise(path):
        arrow = mark_edge((previous, following), color)
        marks.append(VGroup(arrow, mark_block(following, color)))
    return marks


def witness(label, color=TEXT, *, t2c=None):
    return Text(label, font=MONO, font_size=17, color=color, t2c=t2c)


def witness_lines(code, *labels):
    return VGroup(*labels).arrange(DOWN, aligned_edge=LEFT, buff=0.12).next_to(
        code, DOWN, aligned_edge=LEFT, buff=0.24,
    )


def block_operations(listing):
    card = RoundedRectangle(
        width=listing.width,
        height=143 / 90,
        corner_radius=0.07,
        stroke_color=EDGE,
        stroke_width=1.5,
        fill_color=PANEL,
        fill_opacity=1,
    ).next_to(listing, DOWN, aligned_edge=LEFT, buff=0.24)
    heading = Text(f"Block {RPO_NUMBERS['init']}", font=MONO, font_size=17, color=FAST)
    ops = VGroup(
        Text("0   %x = …", font=MONO, font_size=17, color=TEXT),
        Text("1   %y = add %x, %x", font=MONO, font_size=17, color=TEXT),
        Text(f"2   br {RPO_NUMBERS['loop.hdr']}", font=MONO, font_size=17, color=MUTED),
    )
    contents = VGroup(heading, *ops).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
    contents.move_to(card.get_corner(UL) + np.array([0.18, -0.17, 0]), aligned_edge=UL)
    return VGroup(card, contents), ops


def operation_role(operation, label, color, right):
    row = operation.copy().set_color(color)
    role = Text(label, font=MONO, font_size=15, color=color)
    role.move_to([right - 0.18, row.get_center()[1], 0], aligned_edge=RIGHT)
    outline = SurroundingRectangle(
        VGroup(row, role), buff=0.025, corner_radius=0.035,
        color=color, stroke_width=1.6, fill_color=PANEL, fill_opacity=1,
    )
    return VGroup(outline, row, role).set_z_index(4)


class DominanceDefinitionSlides(Slide):
    skip_reversing = True

    def load_excerpts(self):
        source = Path(__file__).with_name("definitions.lean").read_text(encoding="utf-8")
        self.excerpts = {
            excerpt.split()[1]: excerpt
            for excerpt in source.strip().split("\n\n")
            if excerpt.startswith(("def ", "inductive "))
        }

    def definition(self, title, name):
        heading = Text(title, font="DejaVu Sans", font_size=37, weight="BOLD", color=TEXT)
        heading.move_to(point(49, 38), aligned_edge=UL)
        listing = LeanListing(self.excerpts[name])
        self.add(heading, listing)
        self.wait(0.3)
        self.next_slide()
        return heading, listing

    def animate_steps(self, code, steps, *, fast_steps=()):
        previous_focus = None
        previous_example = None
        previous_marks = []
        for index, (lines, marks, example) in enumerate(steps):
            focus = VGroup(*(code.focus(*line) for line in lines))
            transitions = [FadeOut(mark) for mark in previous_marks if mark not in marks]
            entering = [FadeIn(mark) for mark in marks if mark not in previous_marks]
            if entering:
                transitions.append(LaggedStart(*entering, lag_ratio=0.35))
            if previous_focus is None:
                transitions.append(FadeIn(focus))
            else:
                transitions.append(ReplacementTransform(previous_focus, focus))
            readout = []
            if previous_example is not None:
                readout.append(FadeOut(previous_example))
            if example is not None:
                readout.append(FadeIn(example))
            if readout:
                transitions.append(Succession(*readout))
            self.play(*transitions, run_time=0.2 if index in fast_steps else 0.7)
            self.wait(0.25)
            self.next_slide()
            previous_focus, previous_example, previous_marks = focus, example, marks
        self.remove(previous_focus, *previous_marks)
        if previous_example is not None:
            self.remove(previous_example)


class DominanceDefinitionsSlides(DominanceDefinitionSlides):
    def show_paths(self, graph):
        heading, code = self.definition("Paths", "RegionPtr.Path")
        region = mark_region(graph, FAST)
        path_with_loop = ("loop.hdr", "loop.body", "loop.latch", "loop.hdr", "join")
        source = mark_block(path_with_loop[0], DEFINITION)
        prefix_edge = mark_edge(path_with_loop[:2], DEFINITION)
        tail = path_marks(path_with_loop[1:], FAST)
        path_numbers = [RPO_NUMBERS[name] for name in path_with_loop]
        source_number, next_number = path_numbers[:2]
        source_label = witness(f"source = {source_number}", DEFINITION)
        next_label = witness(f"next = {next_number}", FAST)
        witness_lines(code, source_label, next_label)
        tail_numbers = ", ".join(map(str, path_numbers[1:]))
        result = witness(
            f"source :: blocks = {path_numbers}",
            t2c={
                "source": DEFINITION,
                f"[{source_number},": DEFINITION,
                "blocks": FAST,
                f"{tail_numbers}]": FAST,
            },
        )
        self.animate_steps(code, (
            ([(4, 4, FAST)], [region], None),
            ([(5, 5, FAST)],
             [mark_block("join", FAST)], witness_lines(code, witness(f"blocks = [{RPO_NUMBERS['join']}]", FAST))),
            ([(7, 7, FAST)], [region, source, source_label], None),
            ([(8, 8, DEFINITION)], [source, prefix_edge, tail[0], source_label, next_label], None),
            ([(9, 9, FAST)], tail, witness_lines(code, witness(f"blocks = {path_numbers[1:]}", FAST))),
            ([(10, 10, DEFINITION)], [*tail, source, prefix_edge], witness_lines(code, result)),
        ))
        self.remove(heading, code)

    def show_block_dominance(self, graph):
        heading, code = self.definition(
            "Proper block dominance in an SSA region", "BlockPtr.ProperlyDominatesInSSACFGRegion",
        )
        dominator = mark_block("join", DEFINITION)
        dominated = mark_block("exit", DOMINATED)
        candidate = mark_block("init", DEFINITION)
        dead = mark_block("dead", DOMINATED)
        region = mark_region(graph, MUTED)
        dominator_number = str(RPO_NUMBERS["join"])
        dominated_number = str(RPO_NUMBERS["exit"])
        candidate_number = RPO_NUMBERS["init"]
        dominator_label = witness(f"dominator = {dominator_number}", DEFINITION)
        dominated_label = witness(f"dominated = {dominated_number}", DOMINATED)
        roles = witness_lines(code, dominator_label, dominated_label)
        distinct = witness(
            f"{dominator_number} ≠ {dominated_number}",
            t2c={dominator_number: DEFINITION, dominated_number: DOMINATED},
        )
        distinct.next_to(roles, DOWN, buff=0.14).align_to(roles, LEFT)
        other_candidate = witness(f"dominator = {candidate_number}", DEFINITION)
        other_candidate.move_to(dominator_label, aligned_edge=LEFT)
        dead_label = witness("dominated = dead", DOMINATED)
        dead_label.move_to(dominated_label, aligned_edge=LEFT)

        bypass_to_exit = (*BYPASS_PATH, "cleanup", "exit")
        paths = (
            (*FAST_PATH, "commit", "exit"),
            (*FAST_PATH, "cleanup", "exit"),
            bypass_to_exit,
            (*BYPASS_PATH, "commit", "exit"),
        )
        path_nodes = {
            name: mark_block(name, FAST)
            for name in dict.fromkeys(name for path in paths for name in path)
            if name not in {"join", "exit"}
        }
        path_nodes.update(join=dominator, exit=dominated)
        path_edges = {
            edge: mark_edge(edge, FAST)
            for edge in dict.fromkeys(edge for path in paths for edge in pairwise(path))
        }
        path_steps = []
        for path in paths:
            marks = [dominator_label, dominated_label, path_nodes[path[0]]]
            for edge in pairwise(path):
                marks.extend((path_edges[edge], path_nodes[edge[1]]))
            numbers = [RPO_NUMBERS[name] for name in path]
            blocks = witness(f"blocks = {numbers}", FAST).next_to(
                roles, DOWN, aligned_edge=LEFT, buff=0.14,
            )
            path_steps.append(([(7, 10, MUTED)], marks, blocks))

        self.animate_steps(code, (
            ([(3, 3, DEFINITION), (4, 4, DOMINATED), (5, 5, MUTED)],
             [region, dominator, dominated, dominator_label, dominated_label], None),
            ([(6, 6, MUTED)], [dominator, dominated, dominator_label, dominated_label, distinct], None),
            *path_steps,
            ([(7, 10, MUTED)], [candidate, dominated, other_candidate, dominated_label], None),
            ([(7, 10, BYPASS)],
             [candidate, dominated, other_candidate, dominated_label,
              *path_marks(bypass_to_exit[:-1], BYPASS), mark_edge(bypass_to_exit[-2:], BYPASS)], None),
            ([(7, 10, MUTED)], [candidate, dead, other_candidate, dead_label], None),
        ), fast_steps=range(2, 2 + len(path_steps)))
        self.remove(heading, code)

    def show_operation_dominance(self, graph):
        heading, code = self.definition(
            "Proper operation dominance in an SSA region", "OperationPtr.ProperlyDominatesInSSACFGBlock",
        )
        operations, rows = block_operations(code)
        panel_right = operations.get_right()[0]
        block_outline = mark_block("init", FAST)
        dominator = operation_role(rows[0], "dominator", DEFINITION, panel_right)
        dominated = operation_role(rows[1], "dominated", DOMINATED, panel_right)
        region = mark_region(graph, MUTED)
        comparison = witness("0 < 1", t2c={"0": DEFINITION, "1": DOMINATED})
        comparison.next_to(operations, DOWN, buff=0.16)
        self.animate_steps(code, (
            ([(4, 4, DEFINITION)], [block_outline, operations, dominator], None),
            ([(5, 5, DOMINATED)], [block_outline, operations, dominator, dominated], None),
            ([(6, 7, MUTED)], [block_outline, operations, dominator, dominated, region], None),
            ([(8, 8, MUTED)], [block_outline, operations, dominator, dominated], comparison),
        ))
        self.remove(heading, code)

    def construct(self):
        self.load_excerpts()
        graph = place_cfg(control_flow_graph(positions=DEFINITION_BLOCKS, turns=DEFINITION_TURNS))
        self.add(graph)
        self.show_paths(graph)

        heading, code = self.definition("Reachability", "BlockPtr.ReachableFromEntry")
        reachable_blocks = [RPO_NUMBERS[name] for name in BYPASS_PATH]
        entry_number = str(reachable_blocks[0])
        blocks_prefix = "blocks = "
        entry_start = len(blocks_prefix) + 1  # Skip the opening bracket.
        entry_span = f"[{entry_start}:{entry_start + len(entry_number)}]"
        reachability_witness = witness_lines(
            code,
            witness(f"entry = {entry_number}", DEFINITION),
            witness(f"{blocks_prefix}{reachable_blocks}", FAST, t2c={entry_span: DEFINITION}),
        )
        self.animate_steps(code, (
            ([(3, 5, FAST)], path_marks(BYPASS_PATH, FAST, start_color=DEFINITION), reachability_witness),
            ([(3, 5, BYPASS)], [mark_block("entry", BYPASS), mark_block("dead", BYPASS)], None),
        ))
        self.remove(heading, code)

        self.show_block_dominance(graph)
        self.show_operation_dominance(graph)
