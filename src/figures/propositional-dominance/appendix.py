"""Graph regions and the remaining dominance definitions."""

from manim import Arrow, RoundedRectangle, Text, UL, VGroup

from slides import (
    DEFINITION, DOMINATED, EDGE, FAST, MONO, MUTED, PANEL, TEXT,
    DominanceDefinitionSlides, point, witness, witness_lines,
)


class RegionDiagram:
    def __init__(self):
        self.art = VGroup()
        self.frames = {}

    def frame(self, name, label, bounds, *, heading=False):
        left, top, right, bottom = bounds
        box = RoundedRectangle(
            width=(right - left) / 90,
            height=(bottom - top) / 90,
            corner_radius=0.075,
            stroke_width=1.5,
            stroke_color=EDGE,
            fill_color=PANEL,
            fill_opacity=1,
        ).move_to(point((left + right) / 2, (top + bottom) / 2))
        text = Text(label, font=MONO, font_size=18, color=MUTED if heading else TEXT)
        if heading:
            text.move_to(point(left + 12, top + 11), aligned_edge=UL)
        else:
            text.move_to(box)
        self.frames[name] = box, text
        self.art.add(box, text)

    def connect_blocks(self, start, end):
        self.arrow = Arrow(point(*start), point(*end), buff=0, color=EDGE, stroke_width=2.5)
        self.art.add(self.arrow)

    def mark(self, name, color):
        box, text = self.frames[name]
        outline = box.copy().set_fill(opacity=0).set_stroke(color=color, width=3.5)
        return VGroup(outline, text.copy().set_color(color)).set_z_index(4)

    def mark_edge(self):
        return self.arrow.copy().set_color(FAST).set_z_index(4)


def graph_diagram():
    diagram = RegionDiagram()
    diagram.frame("graph", "Graph region", (752, 135, 1238, 624), heading=True)
    diagram.frame("g", "Block g", (802, 211, 1188, 561), heading=True)
    diagram.frame("a", "op a", (851, 296, 1139, 365))
    diagram.frame("b", "op b", (851, 407, 1139, 476))
    return diagram


def region_kinds_diagram():
    diagram = RegionDiagram()
    diagram.frame("ssa", "SSACFG region", (752, 104, 1238, 362), heading=True)
    diagram.frame("3", "Block 3", (776, 166, 971, 332), heading=True)
    diagram.frame("x", "op x", (791, 210, 956, 251))
    diagram.frame("y", "op y", (791, 271, 956, 312))
    diagram.frame("4", "Block 4", (1030, 217, 1214, 282))
    diagram.connect_blocks((971, 249), (1030, 249))
    diagram.frame("graph", "Graph region", (752, 390, 1238, 646), heading=True)
    diagram.frame("g", "Block g", (776, 450, 1214, 619), heading=True)
    diagram.frame("a", "op a", (833, 495, 1157, 536))
    diagram.frame("b", "op b", (833, 556, 1157, 597))
    return diagram


def nested_diagram():
    diagram = RegionDiagram()
    diagram.frame("ssa", "SSACFG region", (739, 104, 1245, 655), heading=True)
    diagram.frame("3", "Block 3", (758, 235, 925, 440), heading=True)
    diagram.frame("x", "op x", (771, 286, 912, 334))
    diagram.frame("y", "op y", (771, 361, 912, 409))
    diagram.frame("4", "Block 4", (972, 171, 1226, 625), heading=True)
    diagram.connect_blocks((925, 337), (972, 337))
    diagram.frame("container", "op container", (987, 224, 1211, 602), heading=True)
    diagram.frame("graph", "Graph region", (1002, 270, 1196, 584), heading=True)
    diagram.frame("g", "Block g", (1017, 320, 1181, 566), heading=True)
    diagram.frame("a", "op a", (1033, 380, 1165, 438))
    diagram.frame("b", "op b", (1033, 469, 1165, 527))
    return diagram


def roles(dominator, dominated, *, ancestor=None, enclosing_ok=None):
    labels = [
        witness(f"dominator = {dominator}", DEFINITION),
        witness(f"dominated = {dominated}", DOMINATED),
    ]
    if ancestor is not None:
        labels.append(witness(f"ancestor = {ancestor}", FAST))
    if enclosing_ok is not None:
        labels.append(witness(f"enclosingOk = {enclosing_ok}", MUTED))
    return labels


class DominanceAppendixSlides(DominanceDefinitionSlides):
    def present(self, title, name, diagram, steps):
        self.add(diagram.art)
        heading, code = self.definition(title, name)
        self.animate_steps(code, [
            (focus, marks, witness_lines(code, *labels))
            for focus, marks, labels in steps
        ])
        self.remove(heading, code, diagram.art)

    def show_graph_dominance(self):
        diagram = graph_diagram()
        block = diagram.mark("g", FAST)
        region = diagram.mark("graph", FAST)
        self.present(
            "Proper block dominance in a graph region",
            "BlockPtr.ProperlyDominatesInGraphRegion",
            diagram,
            [
                ([(3, 3, DEFINITION), (4, 4, DOMINATED)], [block], roles("g", "g")),
                ([(5, 5, FAST)], [block, region], roles("g", "g")),
            ],
        )

        a_dominator = diagram.mark("a", DEFINITION)
        b_dominated = diagram.mark("b", DOMINATED)
        self.present(
            "Proper operation dominance in a graph block",
            "OperationPtr.ProperlyDominatesInGraphBlock",
            diagram,
            [
                ([(4, 4, DEFINITION), (5, 5, DOMINATED)],
                 [block, a_dominator, b_dominated], roles("a", "b")),
                ([(6, 7, FAST)], [block, region, a_dominator, b_dominated], roles("a", "b")),
                ([(4, 4, DEFINITION), (5, 5, DOMINATED), (6, 7, FAST)],
                 [block, region, diagram.mark("b", DEFINITION), diagram.mark("a", DOMINATED)],
                 roles("b", "a")),
            ],
        )

    def show_block_dominance(self):
        diagram = region_kinds_diagram()
        self.present(
            "Proper block dominance in a region",
            "BlockPtr.ProperlyDominatesInRegion",
            diagram,
            [
                ([(3, 3, FAST)],
                 [diagram.mark("ssa", FAST), diagram.mark("3", DEFINITION), diagram.mark("4", DOMINATED),
                  diagram.mark_edge()], roles("3", "4")),
                ([(4, 4, FAST)], [diagram.mark("graph", FAST), diagram.mark("g", FAST)], roles("g", "g")),
            ],
        )
        self.show_enclosing_dominance(
            "Proper block dominance across regions", "BlockPtr.ProperlyDominates",
            dominator="3", ancestor="4", dominated="g",
        )

    def show_operation_dominance(self):
        diagram = region_kinds_diagram()
        self.present(
            "Proper operation dominance in a block",
            "OperationPtr.ProperlyDominatesInBlock",
            diagram,
            [
                ([(4, 6, FAST)],
                 [diagram.mark("ssa", FAST), diagram.mark("3", FAST),
                  diagram.mark("x", DEFINITION), diagram.mark("y", DOMINATED)], roles("x", "y")),
                ([(7, 9, FAST)],
                 [diagram.mark("graph", FAST), diagram.mark("g", FAST),
                  diagram.mark("b", DEFINITION), diagram.mark("a", DOMINATED)], roles("b", "a")),
            ],
        )

        diagram = nested_diagram()
        dominator = diagram.mark("x", DEFINITION)
        self.present(
            "Proper operation dominance in a region",
            "OperationPtr.ProperlyDominatesInRegion",
            diagram,
            [
                ([(4, 6, FAST)],
                 [diagram.mark("3", FAST), dominator, diagram.mark("y", DOMINATED)], roles("x", "y")),
                ([(7, 8, FAST), (9, 9, DEFINITION), (10, 11, DOMINATED), (12, 13, FAST)],
                 [diagram.mark("3", DEFINITION), diagram.mark("4", DOMINATED),
                  diagram.mark_edge(), dominator, diagram.mark("container", DOMINATED)],
                 [*roles("x", "container"), witness("dominatorBlock = 3", DEFINITION),
                  witness("dominatedBlock = 4", DOMINATED)]),
            ],
        )
        self.show_enclosing_dominance(
            "Proper operation dominance across regions", "OperationPtr.ProperlyDominates",
            dominator="x", ancestor="container", dominated="a",
        )

    def show_enclosing_dominance(self, title, name, *, dominator, ancestor, dominated):
        diagram = nested_diagram()
        inner = diagram.mark(dominated, DOMINATED)
        self.present(
            title, name, diagram,
            [
                ([(3, 5, FAST), (6, 6, MUTED)], [diagram.mark(ancestor, DEFINITION), inner],
                 roles(ancestor, dominated, enclosing_ok="true")),
                ([(7, 8, FAST), (9, 9, DEFINITION), (10, 11, MUTED)],
                 [diagram.mark(dominator, DEFINITION), diagram.mark_edge(), diagram.mark(ancestor, FAST), inner],
                 roles(dominator, dominated, ancestor=ancestor, enclosing_ok="false")),
            ],
        )

    def show_dominates(self, title, name, *, dominator, dominated):
        diagram = nested_diagram()
        self.present(
            title, name, diagram,
            [
                ([(2, 2, FAST, 0)], [diagram.mark(dominator, FAST)], roles(dominator, dominator)),
                ([(2, 2, FAST, 1)], [diagram.mark(dominator, DEFINITION), diagram.mark(dominated, DOMINATED)],
                 roles(dominator, dominated, enclosing_ok="true")),
            ],
        )

    def construct(self):
        self.load_excerpts()
        self.show_graph_dominance()
        self.show_block_dominance()
        self.show_operation_dominance()
        self.show_dominates("Operation dominance", "OperationPtr.Dominates", dominator="x", dominated="y")
        self.show_dominates("Block dominance", "BlockPtr.Dominates", dominator="3", dominated="g")
