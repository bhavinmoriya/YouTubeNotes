Good morning Bhavin! Quick notes before today's question: today is Sunday, 2026-12-06, ISO week 48 of 2026. Per your updated rotation (which now includes Combinatorics and Graph Theory, topic = ((W−1) mod 6) + 1), week 48 lands on **Topic 6: Graph Theory**. Also, as a heads-up: this scheduled task runs without access to your computer, so nothing local could be read or changed — everything below is self-contained.

---

# 📐 Question of the Day — Graph Theory

## (a) The Problem

**Problem (Dirac's Theorem).** Let $G$ be a simple graph on $n \geq 3$ vertices such that every vertex has degree at least $n/2$. Prove that $G$ contains a Hamiltonian cycle.

*(Recall: a Hamiltonian cycle is a cycle visiting every vertex exactly once; a simple graph has no loops or multiple edges.)*

---

## (b) Complete Solution

**Setup.** Suppose, for contradiction, that $G$ satisfies $\delta(G) \geq n/2$ but has no Hamiltonian cycle.

**Step 1 — $G$ is connected.**
If $G$ were disconnected, each component would have at least $\delta(G) + 1 \geq n/2 + 1$ vertices, so two components would need more than $n$ vertices — impossible. Hence $G$ is connected.

**Step 2 — Take a longest path.**
Let $P = v_1 v_2 \cdots v_k$ be a longest path in $G$. All neighbors of $v_1$ and of $v_k$ lie on $P$ (otherwise $P$ could be extended). So:

$$\deg(v_1) \geq \frac{n}{2}, \qquad \deg(v_k) \geq \frac{n}{2}.$$

**Step 3 — The key counting argument.**
Define the two sets of indices on the path:

$$A = \{\, i : v_1 v_{i+1} \in E(G) \,\}, \qquad B = \{\, i : v_i v_k \in E(G) \,\}.$$

Then $A \subseteq \{1, \dots, k-1\}$ and $B \subseteq \{1, \dots, k-1\}$, with

$$|A| = \deg(v_1) \geq \frac{n}{2}, \qquad |B| = \deg(v_k) \geq \frac{n}{2}.$$

Since $|A| + |B| \geq n > k - 1$ (note $k \leq n$), the pigeonhole principle forces:

$$A \cap B \neq \emptyset.$$

So there exists an index $i$ with both edges $v_1 v_{i+1}$ and $v_i v_k$ present.

**Step 4 — Build the cycle.**
These two edges let us "rotate" the path into a cycle through all $k$ vertices:

$$C = v_1 v_{i+1} v_{i+2} \cdots v_k v_i v_{i-1} \cdots v_2 v_1.$$

This cycle contains every vertex of $P$.

**Step 5 — Contradiction via maximality.**
If $k < n$, then since $G$ is connected, some vertex $u \notin P$ has a neighbor on $P$, say $u$ is adjacent to $v_j$. But then $u v_j$ together with the cycle $C$ (which contains $v_j$) gives a path with $k+1$ vertices, contradicting the maximality of $P$.

Hence $k = n$, and $C$ is a Hamiltonian cycle. $\blacksquare$

**Remark.** This is exactly the proof idea behind Ore's theorem ($\deg(u) + \deg(v) \geq n$ for every non-adjacent pair) and Bondy–Chvátal's closure theory, which unify almost all Hamiltonian sufficiency conditions.

---

<!-- ## (c) Video Script (2 minutes) -->
<!--  -->
<!-- **🎯 Hook — 0:00–0:15** -->
<!-- "One of the oldest questions in graph theory: when does a network guarantee a loop visiting every point exactly once? In 1952, Dirac gave a shockingly simple answer: just make sure every point is connected to at least half of everything." -->
<!--  -->
<!-- **📋 Problem Setup — 0:15–1:15** -->
<!-- - Define the graph $G$ on $n \geq 3$ vertices, minimum degree $\delta(G) \geq n/2$ (0:15–0:35). -->
<!-- - Show a quick visual: complete graph works; sparse chain of two cliques joined by one edge fails, because the bridge endpoints have low degree (0:35–0:55). -->
<!-- - State the claim: under this degree condition, a Hamiltonian cycle *must* exist. "No clever construction needed — it's forced" (0:55–1:15). -->
<!--  -->
<!-- **🔍 Solution Walkthrough — 1:15–2:00** -->
<!-- - Take a longest path $P = v_1 \cdots v_k$; both endpoints' neighbors lie on it (1:15–1:30). -->
<!-- - Two sets $A, B$ of "forward" and "backward" neighbor indices, each of size at least $n/2$; pigeonhole: they overlap (1:30–1:45). -->
<!-- - Overlap gives the rotation trick, closing the path into a cycle; connectivity forces $k = n$. Done (1:45–2:00). -->
<!--  -->
<!-- **💡 Takeaway — 2:00–2:15** -->
<!-- "Dirac's proof shows a master pattern: extremal choices plus a pigeonhole overlap turn local density into a global structure. The same rotation argument powers Ore's theorem and graph closure theory. Local conditions, global consequences." -->
<!--  -->
<!-- *(Trim the setup example if you run long — the walkthrough is the priority.)* -->

---

## (d) Follow-up Question to Ponder

Show that Dirac's bound is **sharp**: for even $n$, construct a graph on $n$ vertices with minimum degree exactly $n/2 - 1$ that has **no** Hamiltonian cycle. (Hint: two cliques $K_{n/2+1}$ sharing exactly one vertex.)

---

**Tomorrow's flavor:** still within Graph Theory — expect a shift toward colorings, planarity, or a spectral/eigenvalue result on graphs.
