-- Excerpts from Veir/Dominance/Basic.lean at 4a7b8c795414ace978f0cc8d74d40acf30299a85.

inductive RegionPtr.Path (region : RegionPtr) (ctx : WfIRContext OpInfo) :
    BlockPtr → BlockPtr → List BlockPtr → Prop where
  | Single {block : BlockPtr}
      (parent : (block.get! ctx.raw).parent = some region) :
      region.Path ctx block block [block]
  | Cons {source next target : BlockPtr} {blocks : List BlockPtr}
      (parent : (source.get! ctx.raw).parent = some region)
      (successor : next ∈ source.getSuccessors! ctx.raw)
      (tail : region.Path ctx next target blocks) :
      region.Path ctx source target (source :: blocks)

def BlockPtr.ReachableFromEntry (block : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop :=
  ∃ entry blocks,
    (region.get! ctx.raw).firstBlock = some entry ∧
    region.Path ctx entry block blocks

def BlockPtr.ProperlyDominatesInSSACFGRegion (dominator dominated : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop :=
  (dominator.get! ctx.raw).parent = some region ∧
  (dominated.get! ctx.raw).parent = some region ∧
  region.hasSSADominance ctx = true ∧
  dominator ≠ dominated ∧
  ∀ entry blocks,
    (region.get! ctx.raw).firstBlock = some entry →
    region.Path ctx entry dominated blocks →
    dominator ∈ blocks

def OperationPtr.ProperlyDominatesInSSACFGBlock
    (dominator dominated : OperationPtr) (block : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop :=
  ∃ dominatorParent : (dominator.get! ctx.raw).parent = some block,
  ∃ dominatedParent : (dominated.get! ctx.raw).parent = some block,
  (block.get! ctx.raw).parent = some region ∧
  region.hasSSADominance ctx = true ∧
  dominator.idxInParent ctx.raw < dominated.idxInParent ctx.raw

def BlockPtr.ProperlyDominatesInGraphRegion (dominator dominated : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop :=
  (dominator.get! ctx.raw).parent = some region ∧
  (dominated.get! ctx.raw).parent = some region ∧
  region.hasSSADominance ctx = false

def OperationPtr.ProperlyDominatesInGraphBlock
    (dominator dominated : OperationPtr) (block : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop :=
  (dominator.get! ctx.raw).parent = some block ∧
  (dominated.get! ctx.raw).parent = some block ∧
  (block.get! ctx.raw).parent = some region ∧
  region.hasSSADominance ctx = false

inductive BlockPtr.ProperlyDominatesInRegion (dominator dominated : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop where
  | Ssa (dominance : dominator.ProperlyDominatesInSSACFGRegion dominated region ctx)
  | Graph (dominance : dominator.ProperlyDominatesInGraphRegion dominated region ctx)

inductive BlockPtr.ProperlyDominates (dominator dominated : BlockPtr) (ctx : WfIRContext OpInfo)
    : (enclosingOk : Bool) → Prop where
  | Ancestor
      (ancestor : (IRNode.block dominator).Ancestor (.block dominated) ctx)
      (hNe : dominator ≠ dominated)
      : ProperlyDominates dominator dominated ctx true
  | AncestorDominatedInRegion (ancestor : BlockPtr) (region : RegionPtr)
      (hAncestor : (IRNode.block ancestor).Ancestor (.block dominated) ctx)
      (h : dominator.ProperlyDominatesInRegion ancestor region ctx)
      (enclosingOk : Bool)
      : ProperlyDominates dominator dominated ctx enclosingOk

inductive OperationPtr.ProperlyDominatesInBlock
    (dominator dominated : OperationPtr) (block : BlockPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop where
  | Ssa
      (dominance :
        dominator.ProperlyDominatesInSSACFGBlock dominated block region ctx)
  | Graph
      (dominance :
        dominator.ProperlyDominatesInGraphBlock dominated block region ctx)

inductive OperationPtr.ProperlyDominatesInRegion
    (dominator dominated : OperationPtr) (region : RegionPtr)
    (ctx : WfIRContext OpInfo) : Prop where
  | SameBlock {block : BlockPtr}
      (dominance :
        dominator.ProperlyDominatesInBlock dominated block region ctx)
  | BlockDominance {dominatorBlock dominatedBlock : BlockPtr}
      (hDominatorBlock :
        (dominator.get! ctx.raw).parent = some dominatorBlock)
      (hDominatedBlock :
        (dominated.get! ctx.raw).parent = some dominatedBlock)
      (dominance :
        dominatorBlock.ProperlyDominatesInRegion dominatedBlock region ctx)

inductive OperationPtr.ProperlyDominates (dominator dominated : OperationPtr)
    (ctx : WfIRContext OpInfo) : (enclosingOk : Bool) → Prop where
  | Ancestor
      (ancestor : (IRNode.operation dominator).Ancestor (.operation dominated) ctx)
      (hNe : dominator ≠ dominated)
      : ProperlyDominates dominator dominated ctx true
  | AncestorDominatedInRegion {ancestor : OperationPtr} {region : RegionPtr}
      (hAncestor : (IRNode.operation ancestor).Ancestor (.operation dominated) ctx)
      (dominance : dominator.ProperlyDominatesInRegion ancestor region ctx)
      (enclosingOk : Bool)
      : ProperlyDominates dominator dominated ctx enclosingOk

def OperationPtr.Dominates (dominator dominated : OperationPtr) (ctx : WfIRContext OpInfo) : Prop :=
  dominator = dominated ∨ dominator.ProperlyDominates dominated ctx true

def BlockPtr.Dominates (dominator dominated : BlockPtr) (ctx : WfIRContext OpInfo) : Prop :=
  dominator = dominated ∨ dominator.ProperlyDominates dominated ctx true
