# The three barriers

Most attempted proofs of P vs NP can be refuted without reading them, because
the *technique* is known in advance not to be strong enough. Three
meta-theorems rule out three whole styles of argument. A proof has to escape
all three at once.

`nplab research barriers` prints these as questions, and
`nplab.research.barriers.review` takes a sketch's answers and reports what it
is still behind.

## Relativization (Baker, Gill and Solovay, 1975)

There are oracles A and B with P^A = NP^A and P^B != NP^B. So any argument that
stays true when every machine is given the same oracle cannot decide the
question: it would prove the same thing relative to A and to B, and those
disagree.

Simulation and diagonalization relativize. The time hierarchy theorem, which
separates P from EXP, relativizes, which is why it is provable and why it does
not help here.

**Escaping it** means using a step that breaks in the presence of an oracle:
counting gates, the structure of the circuit, a property of the formula itself.

## Natural proofs (Razborov and Rudich, 1994)

A circuit lower bound usually works by finding a property that the hard
function has and that functions with small circuits do not. Call the property
*natural* if it is

* **constructive**: decidable in time polynomial in the 2^n-long truth table, and
* **large**: held by at least a 1/2^O(n) fraction of all functions.

If strong pseudorandom generators exist, which is widely believed and is implied
by the hardness of problems like factoring, then no natural property can prove
super-polynomial circuit lower bounds. The reason is self-defeating: a
constructive, large property is itself an efficient test that distinguishes
random functions from pseudorandom ones, so it would break the generators.

Most combinatorial lower-bound techniques are natural. That includes the ones
that did work on restricted circuit classes, which is why those results stopped
where they did.

**Escaping it** means a property that is not constructive, or not large: it has
to use something only the specific hard function has, such as
self-reducibility, completeness, or an algebraic identity.

## Algebrization (Aaronson and Wigderson, 2008)

Arithmetization, which lifts Boolean formulas to low-degree polynomials, is the
technique behind IP = PSPACE, and it does not relativize, so for a while it
looked like the way out. Aaronson and Wigderson showed it has a barrier of its
own: results provable this way hold relative to algebraic extensions of
oracles, and such extensions exist on both sides of P vs NP.

**Escaping it** means an argument that fails when the oracle is extended to a
low-degree polynomial over a large field, so pure arithmetization is not enough.

## The one argument that threads all three

Williams (2011) proved NEXP is not in ACC^0, using a connection between
circuit lower bounds and faster-than-brute-force satisfiability algorithms. The
argument is non-relativizing, non-naturalizing and non-algebrizing. It is also
about a class far above NP and a circuit class far below general circuits,
which is a fair measure of the distance left to cover.

## Errors that sink most attempts before the barriers do

The barriers are for arguments that are coherent. Most are not, and fail on one
of these, which `nplab research barriers` also asks about:

| Error | Why it is fatal |
|---|---|
| Fast on the instances tried | Worst-case complexity is about every instance. Run it through `nplab research attack`. |
| Pseudo-polynomial running time | A bound of O(n * T) where T is a numeric value is exponential in the input's bit length. Subset sum's DP is the textbook case. |
| An exponential-size object built along the way | Space lower-bounds time, so an exponential table means exponential time, however cheap each step is. |
| Average-case instead of worst-case | Random 3-SAT being easy or hard says nothing directly about P vs NP. |
| "No solution" from an incomplete search | WalkSAT returning nothing means it found nothing in its flip budget, never that the formula is unsatisfiable. |
| A reduction with more than polynomial blow-up | It does not transfer the complexity claim. |

## Further reading

- Baker, Gill, Solovay, *Relativizations of the P =? NP question*, SIAM J. Comput. 4(4), 1975.
- Razborov, Rudich, *Natural proofs*, JCSS 55(1), 1997.
- Aaronson, Wigderson, *Algebrization: a new barrier in complexity theory*, ACM ToCT 1(1), 2009.
- Williams, *Non-uniform ACC circuit lower bounds*, CCC 2011.
- Aaronson, *P =? NP*, in Open Problems in Mathematics, 2016: the survey to read first.
