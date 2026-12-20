/-
P and NP, over an abstract machine model.

The model is a parameter rather than a fixed Turing machine, so the
definitions say exactly which assumptions the statements rest on: a
step-bounded run, more steps never undoing an answer, a way to pair an input
with a certificate, and a way to turn a decider into a verifier that ignores
its certificate. Any reasonable machine model satisfies all four.
-/
import NPLab.Basic

namespace NPLab

/-- An abstract model of computation with an explicit step budget. -/
structure Model where
  /-- The programs of the model. -/
  Program : Type
  /-- `run p x fuel` is the answer of program `p` on input `x` within `fuel`
  steps, or `none` when it has not answered yet. -/
  run : Program → Word → Nat → Option Bool
  /-- An answer, once given, does not change when the program is given more steps. -/
  run_mono : ∀ (p : Program) (x : Word) (f g : Nat) (b : Bool),
    f ≤ g → run p x f = some b → run p x g = some b
  /-- Pairing an input with a certificate. -/
  pair : Word → Word → Word
  /-- Turn a program into one that reads a pair and ignores the second component. -/
  ignoreSnd : Program → Program
  /-- `ignoreSnd p` behaves on `pair x w` exactly as `p` behaves on `x`. -/
  ignoreSnd_run : ∀ (p : Program) (x w : Word) (f : Nat),
    run (ignoreSnd p) (pair x w) f = run p x f

variable (M : Model)

/-- `p` decides `L` within the bound `t`: on every input it answers, and the
answer is the right one. -/
def Decides (p : M.Program) (L : Language) (t : PolyBound) : Prop :=
  ∀ x : Word, M.run p x (t.eval x.length) = some (L x)

/-- `L` is in P: some program decides it within some polynomial bound. -/
def InP (L : Language) : Prop :=
  ∃ (p : M.Program) (t : PolyBound), Decides M p L t

/-- `V` verifies `L` with certificates of length at most `b` and running time
at most `t`: a word is in `L` exactly when some short certificate makes `V`
accept the pair. -/
def Verifies (V : M.Program) (L : Language) (t b : PolyBound) : Prop :=
  ∀ x : Word, L x = true ↔
    ∃ w : Word, w.length ≤ b.eval x.length ∧
      M.run V (M.pair x w) (t.eval x.length) = some true

/-- `L` is in NP: some program verifies it with polynomially long certificates
in polynomial time. -/
def InNP (L : Language) : Prop :=
  ∃ (V : M.Program) (t b : PolyBound), Verifies M V L t b

/-- Everything decidable in polynomial time is verifiable in polynomial time:
ignore the certificate. This is the easy half of P vs NP, and it is the only
half anyone can prove. -/
theorem inP_imp_inNP {L : Language} (h : InP M L) : InNP M L := by
  obtain ⟨p, t, hp⟩ := h
  refine ⟨M.ignoreSnd p, t, PolyBound.zero, ?_⟩
  intro x
  constructor
  · intro hx
    refine ⟨[], ?_, ?_⟩
    · simp
    · rw [M.ignoreSnd_run p x [] (t.eval x.length), hp x, hx]
  · intro hw
    obtain ⟨w, _, hrun⟩ := hw
    rw [M.ignoreSnd_run p x w (t.eval x.length), hp x] at hrun
    exact Option.some.inj hrun

/-- `L` reduces to `K` by the map `f`: membership is preserved in both
directions. The map is required to be computable in polynomial time by the
hypothesis `hf` wherever a reduction is used; stating the map separately keeps
that assumption visible. -/
def MapReduces (f : Word → Word) (L K : Language) : Prop :=
  ∀ x : Word, L x = K (f x)

/-- `K` is NP-hard for the map reductions of this model: every language in NP
reduces to it. The reductions themselves have to be polynomial-time, which is
supplied as `PolyComputable`. -/
def NPHard (PolyComputable : (Word → Word) → Prop) (K : Language) : Prop :=
  ∀ L : Language, InNP M L → ∃ f : Word → Word, PolyComputable f ∧ MapReduces f L K

/-- NP-complete: in NP and NP-hard. -/
def NPComplete (PolyComputable : (Word → Word) → Prop) (K : Language) : Prop :=
  InNP M K ∧ NPHard M PolyComputable K

/-- P = NP, as a statement about this model. -/
def PEqNP : Prop := ∀ L : Language, InNP M L → InP M L

/-- P ≠ NP, as a statement about this model: some language is verifiable but
not decidable in polynomial time. -/
def PNeNP : Prop := ∃ L : Language, InNP M L ∧ ¬ InP M L

/-- The two statements are exclusive: NP always contains at least one language
(for instance the empty one), so P = NP and P ≠ NP cannot both hold. -/
theorem not_both (h : PEqNP M) : ¬ PNeNP M := by
  intro hne
  obtain ⟨L, hL, hnot⟩ := hne
  exact hnot (h L hL)

/-- If one NP-complete language is in P, and P is closed under the reductions
used, then P = NP. This is why a single polynomial algorithm for SAT would
settle the question. The closure assumption is explicit: it is exactly what a
machine model has to provide, and nothing here proves it. -/
theorem pEqNP_of_complete_inP
    (PolyComputable : (Word → Word) → Prop)
    (K : Language)
    (hK : NPComplete M PolyComputable K)
    (hKP : InP M K)
    (closure : ∀ (L : Language) (f : Word → Word),
      PolyComputable f → MapReduces f L K → InP M K → InP M L) :
    PEqNP M := by
  intro L hL
  obtain ⟨f, hf, hred⟩ := hK.2 L hL
  exact closure L f hf hred hKP

end NPLab
