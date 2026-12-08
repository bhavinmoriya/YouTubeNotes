Here are the top free collections of 100+ clever calculus integrals with solutions, followed by 10 classic "trick" integrals worked out step-by-step so you can start practicing right away. [1] (/goto?url=CAESlwEBxCJF11bZiEja_UOH7KF6WQ_DO6qibmn2XT45alrJuyizg0iKO_BjSRCHZ3o4ltUr8iHdc7IaEd2jw0WaRASkFuuXkI8LeZZZ3Ub4ViO_MNvGhDtASwgZT7stUuxw_R0P72pUYqf31IHWbpZLh9wrg7xH-m5xhBPUAcAGHJ8eL2z111Zc3Ro9zFjprQtrZErZp979ocVh), [2] (/goto?url=CAESjAEBxCJF1xdO6eakmK3_gwuPxcxiMzmCWnmv12UfVACPTHJ-8tiblSkHdviNTaEhofXNEkKslj-2kWrBEaQm_2qLIX0TnJ9wdV6DN0VcgFasntdRM8JrgARKO9zGWI-fV56DeTugVhl4yiY4FfaftqCjgD4Mk6yy7gOzFJw-r3dr8WgnmdTSm8ZVs30Mng)

Best Collections of 100+ Integrals with Solutions

• MIT Integration Bee & Tournament Prep: 100 Integrals Problem to Practice (ResearchGate) is a free preprint PDF by Prakash Pant containing 184 advanced integrals. It focuses heavily on clever competition tricks like Feynman's technique, the King's property, and special functions. [1] (/goto?url=CAESjAEBxCJF1xdO6eakmK3_gwuPxcxiMzmCWnmv12UfVACPTHJ-8tiblSkHdviNTaEhofXNEkKslj-2kWrBEaQm_2qLIX0TnJ9wdV6DN0VcgFasntdRM8JrgARKO9zGWI-fV56DeTugVhl4yiY4FfaftqCjgD4Mk6yy7gOzFJw-r3dr8WgnmdTSm8ZVs30Mng)
• Calculus 1 & 2 Classics: 100 Integration Examples with Solutions (Scribd) compiles 101 problems originally solved by YouTuber blackpenredpen. It covers clever substitutions, tabular integration by parts, and trigonometric identities with full handwritten-style steps. [1] (/goto?url=CAESlwEBxCJF11bZiEja_UOH7KF6WQ_DO6qibmn2XT45alrJuyizg0iKO_BjSRCHZ3o4ltUr8iHdc7IaEd2jw0WaRASkFuuXkI8LeZZZ3Ub4ViO_MNvGhDtASwgZT7stUuxw_R0P72pUYqf31IHWbpZLh9wrg7xH-m5xhBPUAcAGHJ8eL2z111Zc3Ro9zFjprQtrZErZp979ocVh)
• High-School Competition Drills: Jim Coroneos 100 Integrals Solutions (Scribd) provides worked answers to the famous Australian Extension 2 problem set. These problems test algebraic manipulation and creative substitutions without requiring advanced university theorems. [1] (/goto?url=CAESXgHEIkXXlcp1CGvT_g2euAQeZR9YkzHgRTiX6Itedpbg2JeO-gEMvkClEKeRFjTrUCwcJl_wIfr8m5IEXtQ4bS9AiVJs80lH4r8wTVRGvobg2JSswoeZL47O4eloohQ), [2] (/goto?url=CAEShgEBxCJF1_3VlmRJFG79IZbsugSBZI4mDqxuuaIdDa3w7l7DmHV8EfybCd8wuRR42_ng9snPvMjvkBgcQKvH4kAN80w6m8UhySa5MifGxLt6TQgippbqoYOfl9Q0tXefwfWLcd8tpXmv-UbFM_cicBEqslvxNou7i3Foz0w5vykS8FmNB-148w)
• Video Walkthroughs: 100 Integrals Marathon (YouTube) walks through 100 integrals continuously on a whiteboard. Watching the setup for each problem helps you spot visual patterns before committing to long algebra. [1] (/goto?url=CAESYwHEIkXXhqIgqJ7Hh_7Xv-p32eGSLkcapMLOhwVxbfnVIOX2ytVlMtXZO1CRL1NLQsFeNryvIvKkcRhzpfAYCJb6Rn-QCPxa8Eb3fdwL_ADw8jeFTnGovbUVKdy964aAQsavUA)

10 Clever Integrals with Step-by-Step Solutions


1. The King's Property (Symmetry Trick)

Problem: Evaluate \(\int_{0}^{\pi/2} \frac{\sin^3 x}{\sin^3 x + \cos^3 x} \, dx\)
• Trick: Use the reflection identity \(\int_{0}^{a} f(x)\,dx = \int_{0}^{a} f(a - x)\,dx\).
• Solution: Let I be the integral. Replacing x with \(\frac{\pi}{2} - x\) turns \(\sin x\) into \(\cos x\) and vice versa:
\(I=\int _{0}^{\pi /2}\frac{\cos ^{3}x}{\cos ^{3}x+\sin ^{3}x}\,dx\)
Adding the original integral and the reflected integral gives:
\(2I=\int _{0}^{\pi /2}\frac{\sin ^{3}x+\cos ^{3}x}{\sin ^{3}x+\cos ^{3}x}\,dx=\int _{0}^{\pi /2}1\,dx=\frac{\pi }{2}\)
Dividing by 2 yields \(I = \frac{\pi}{4}\).

2. Hidden Product Rule

Problem: Evaluate \(\int e^x \left(\frac{1}{x} + \ln x\right) dx\)
• Trick: Spot the pattern \(\int e^x (f(x) + f'(x)) \, dx = e^x f(x) + C\).
• Solution: Set \(f(x) = \ln x\), which makes \(f'(x) = \frac{1}{x}\). By the reverse product rule, the answer is immediately \(e^x \ln x + C\).

3. Adding Zero (Algebraic Split)

Problem: Evaluate \(\int \frac{x^2}{x^2 + 1} \, dx\)
• Trick: Add and subtract 1 in the numerator to avoid polynomial long division.
• Solution: Rewrite the integrand:
\(\int \frac{(x^{2}+1)-1}{x^{2}+1}\,dx=\int \left(1-\frac{1}{x^{2}+1}\right)dx\)
Integrating term-by-term gives \(x - \arctan(x) + C\).

4. Factoring Out the Highest Power

Problem: Evaluate \(\int \frac{1}{x(x^7 + 1)} \, dx\)
• Trick: Pull x⁷ out of the parentheses so the numerator becomes the derivative of the inside.
• Solution: Rewrite the denominator as x⁸(1 + x⁻⁷):
\(\int \frac{x^{-8}}{1+x^{-7}}\,dx\)
Substitute u = 1 + x⁻⁷, so du = -7x⁻⁸ dx. The integral becomes \(-\frac{1}{7} \int \frac{du}{u}\), which evaluates to \(-\frac{1}{7} \ln\vert{}1 + x^{-7}\vert{} + C\).

5. Even-Odd Function Cancellation

Problem: Evaluate \(\int_{-2}^{2} \left(x^5 \cos^3 x + \sin^7 x + 3\right) dx\)
• Trick: Over a symmetric interval \([-a, a]\), any odd function integrates to 0.
• Solution: Both \(x^5 \cos^3 x\) and \(\sin ^{7}x\) are odd functions because replacing x with -x negates the expression. They cancel out completely, leaving only \(\int_{-2}^{2} 3 \, dx = 3(2 - (-2)) =\) 12.

6. "Invisible" Integration by Parts

Problem: Evaluate \(\int \ln x \, dx\)
• Trick: Treat the integrand as \(1 \cdot \ln x\).
• Solution: Use integration by parts (\(\int u \, dv = uv - \int v \, du\)) with \(u = \ln x\) (\(du = \frac{1}{x}dx\)) and dv = 1 dx (v = x):
\(\int \ln x\,dx=x\ln x-\int x\cdot \frac{1}{x}\,dx=x\ln x-\int 1\,dx\)
This simplifies to \(x \ln x - x + C\).

7. Multiplying by a Clever Form of 1

Problem: Evaluate \(\int \frac{1}{1 + e^x} \, dx\)
• Trick: Multiply the top and bottom by \(e^{-x}\) to set up a clean u-substitution.
• Solution:
\(\int \frac{e^{-x}}{e^{-x}+1}\,dx\)
Let \(u = e^{-x} + 1\), so \(du = -e^{-x} \, dx\). The integral becomes \(-\int \frac{du}{u} =\) \(-\ln(e^{-x} + 1) + C\) (which also simplifies to \(x - \ln(1 + e^x) + C\)).

8. Completing the Square Under a Root

Problem: Evaluate \(\int \frac{1}{\sqrt{2x - x^2}} \, dx\)
• Trick: Rewrite the quadratic inside the square root into the form a² - u².
• Solution: Note that 2x - x² = 1 - (x² - 2x + 1) = 1 - (x - 1)²:
\(\int \frac{1}{\sqrt{1-(x-1)^{2}}}\,dx\)
Using the standard inverse sine form \(\int \frac{du}{\sqrt{1 - u^2}} = \arcsin(u) + C\), the result is \(\arcsin(x - 1) + C\).

9. Weierstrass Substitution (Tangent Half-Angle)

Problem: Evaluate \(\int \frac{1}{1 + \sin x + \cos x} \, dx\)
• Trick: For rational functions of \(\sin x\) and \(\cos x\), substitute \(t = \tan(x/2)\).
• Solution: Using \(\sin x = \frac{2t}{1+t^2}\), \(\cos x = \frac{1-t^2}{1+t^2}\), and \(dx = \frac{2}{1+t^2} \, dt\):
\(\int \frac{1}{1+\frac{2t}{1+t^{2}}+\frac{1-t^{2}}{1+t^{2}}}\cdot \frac{2}{1+t^{2}}\,dt=\int \frac{2}{(1+t^{2})+2t+(1-t^{2})}\,dt=\int \frac{2}{2+2t}\,dt=\int \frac{1}{1+t}\,dt\)
Integrating gives \(\ln\vert{}1 + t\vert{} + C =\) \(\ln\left\vert{}1 + \tan\left(\frac{x}{2}\right)\right\vert{} + C\). [1] (/goto?url=CAESgAEBxCJF1yr_XXn4ykhYwPrAFCHY_zy9NOzkOjahPrwHdQEVPT4y-6kEH7gOW_3et2l7MuB5eXZqKN2IyvqmAY5TaORJ8lUbmmjvTo_iq-O1ODmwE4UFjG0P0zmXaMDQ7vqN-EtFsxY0eFemLbqFxB43BAleuzoE3ku770XXgqgFOA)

10. Differentiating Under the Integral Sign (Feynman's Technique)

Problem: Evaluate \(\int_{0}^{1} \frac{x^2 - 1}{\ln x} \, dx\)
• Trick: Introduce a parameter b to eliminate the \(\ln x\) in the denominator.
• Solution: Define \(I(b) = \int_{0}^{1} \frac{x^b - 1}{\ln x} \, dx\), where we want I(2) and know I(0) = 0. Differentiating with respect to b brings down \(\ln x\):
\(I^{\prime }(b)=\int _{0}^{1}\frac{x^{b}\ln x}{\ln x}\,dx=\int _{0}^{1}x^{b}\,dx=\left[\frac{x^{b+1}}{b+1}\right]_{0}^{1}=\frac{1}{b+1}\)
Integrating back with respect to b gives \(I(b) = \ln(b + 1) + C\). Since I(0) = 0, C = 0. Plugging in b = 2 yields \(I(2) = \ln 3\). [1] (/goto?url=CAESjAEBxCJF1xdO6eakmK3_gwuPxcxiMzmCWnmv12UfVACPTHJ-8tiblSkHdviNTaEhofXNEkKslj-2kWrBEaQm_2qLIX0TnJ9wdV6DN0VcgFasntdRM8JrgARKO9zGWI-fV56DeTugVhl4yiY4FfaftqCjgD4Mk6yy7gOzFJw-r3dr8WgnmdTSm8ZVs30Mng)
Would you like me to generate more worked problems focused on a specific technique (like Feynman's technique, contour integration, or Integration Bee speed tricks), or create a custom practice quiz for your current calculus level?
