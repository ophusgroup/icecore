---
title: From projection to multislice
description: Five imaging models, each adding one physical effect, with their equations, times and limits.
---

An imaging model turns the electrostatic potential of the sample into the electron wave at its exit face, and then into an image. We compare five. Each one adds one effect to the one before it. The weak phase image, the contrast transfer function, and multislice follow @kirkland2010.

In the equations, $\sigma$ is the interaction constant, so that $\sigma V$ is a phase in radians, $V$ is the projected potential of the whole lamella, $V_n$ is the projected potential of slice $n$, $p_n$ propagates the wave from slice $n$ to the exit face, $\mu_n$ is the absorption coefficient in slice $n$, $\Delta z$ is the slice thickness, and ⊗ is a convolution.

::::{grid} 1 2 3 3
:::{card}
![Weak phase](../assets/figures/method-1-weak-phase.png)

Small phase, one plane. 1.4 s (estimate)
:::
:::{card}
![Strong phase](../assets/figures/method-2-strong-phase.png)

Full phase, one plane. 1.3 s (estimate)
:::
:::{card}
![Single scattering](../assets/figures/method-3-single-scattering.png)

One event, at its own depth. 9 s (estimate)
:::
:::{card}
![Multislice](../assets/figures/method-4-multislice.png)

Every elastic path, slice by slice. 31 s (estimate)
:::
:::{card}
![Absorptive multislice](../assets/figures/method-5-absorptive-multislice.png)

Multislice, and removes energy losses. 34 s
:::
::::

Times are for one 200 nm image of 4096² pixels with 2.5 Å slices on one NVIDIA L40S GPU, with the atoms already made. The estimates are scaled from another GPU and the real time could be up to 2× shorter or longer. Weak phase and strong phase do the same work, so the difference between them is timing noise.

## Weak phase

```{figure} ../assets/figures/weak-phase.png
:label: fig-weak
:alt: Rms phase against thickness, and error of the weak phase image against the strong phase image

Left: rms phase of the lamella inside the 10 mrad aperture. Right: weak phase image against strong phase image, over the shot noise of one tilt.
```

$$
\begin{aligned}
\psi(r) &\approx 1 + i\sigma V(r) \\
I(q) &= \delta(q) + 2\sigma V(q)\,A(q)\,\sin\chi(q)
\end{aligned}
$$

Here $\psi$ is the exit wave at position $r$, $I(q)$ is the image at spatial frequency $q$, $\delta$ is the unscattered beam, $A$ is the aperture, and $\chi$ is the phase of the lens aberrations. The image is linear in the projected potential, with one contrast transfer function (CTF).

The phase is not weak in a thick lamella. It reaches 1.1 rad rms at 800 nm. Against the strong phase image, weak phase exceeds 10% of the shot noise of one tilt above about 100 nm.

## Strong phase

```{figure} ../assets/figures/strong-phase.png
:label: fig-strong
:alt: Contrast of scatterers spread through the lamella, relative to a projection

Contrast transfer of scatterers spread evenly through the lamella, relative to a projection.
```

$$
\begin{aligned}
\psi(r) &= \exp\!\left[i\sigma V(r) - \tfrac{1}{2}\mu(r)\right] \\
I(r) &= \left|\mathcal{F}^{-1}\!\left[\Psi(q)\,A(q)\,e^{-i\chi(q)}\right]\right|^2
\end{aligned}
$$

Here $\mu$ is the projected absorption, $\Psi$ is the Fourier transform of $\psi$, and $\mathcal{F}^{-1}$ is the inverse transform. The phase is complete, but all scattering happens in one plane at one defocus. Averaging the CTF over the defocus spread of a lamella of thickness $t$ multiplies the contrast by $\mathrm{sinc}(\lambda q^2 t/2)$, where $\lambda$ is the wavelength. For 3 Å side chains this is gone at 91 nm, for 7 Å helices at 500 nm, and for 20 Å shapes at 4.1 µm. A 50 nm lamella keeps 58% of the side chain contrast that a projection gives.

## Single scattering

$$
\psi = 1 + i\sigma \sum_n p_n \otimes V_n
$$

Each electron scatters at most once, at its own depth and so at its own defocus. This fixes the depth of field, and the terms beyond first order are still missing.

## Multislice

```{figure} ../assets/figures/multiple-scattering.png
:label: fig-multiple
:alt: Fraction of electrons scattered once and more than once against thickness

Fraction of electrons scattered once and more than once, for an elastic mean free path of 670 nm in ice. The mean free path is a first-Born calculation at 0.94 g/cm³. We found no published measurement at 300 kV.
```

$$
\begin{aligned}
\psi_{n+1}(r) &= p_{\Delta z}(r) \otimes \left[t_n(r)\,\psi_n(r)\right] \\
t_n(r) &= \exp[i\sigma V_n(r)] \\
P_{\Delta z}(q) &= \exp(-i\pi\lambda q^2 \Delta z)
\end{aligned}
$$

Here $\psi_n$ is the wave at slice $n$, $t_n$ is the transmission of that slice, and $P_{\Delta z}$ is the Fourier transform of the propagator $p_{\Delta z}$ over one slice. This is the multislice method of @cowley1957. Every elastic path is followed. At 800 nm, 33% of the electrons scatter more than once.

## Absorptive multislice

```{figure} ../assets/figures/absorptive.png
:label: fig-absorptive
:alt: Zero-loss beam against thickness, and error of a 20 eV slit against the absorptive model

Left: beam left in the zero-loss image. Right: a 20 eV slit against the absorptive model, over the shot noise of one tilt. The right panel is an estimate.
```

$$
t_n(r) = \exp\!\left[i\sigma V_n(r) - \tfrac{1}{2}\mu_n(r)\,\Delta z\right]
$$

The absorption $\mu_n$ removes the electrons that lost energy and that the filter rejects, with a mean distance $L_\mathrm{in}$ = 395 nm between losses for a 15 eV slit [@rice2018]. These are plasmon and valence losses near 20 eV. Phonon losses of a few meV pass any slit and are not modeled.

The absorptive term sets the dose that is left in the image: at 800 nm, 5.7% of the electrons, against 50% without it. It hardly changes the contrast, by at most 0.02% of the shot noise of one tilt from 25 to 800 nm. This model is the reference for every error on this site.

Other simulators make other choices here. InSilicoTEM uses an absorptive term [@vulovic2013], cisTEM adds frozen plasmons [@himes2021], and Parakeet uses still atoms with no aperture by default [@parkhurst2021].
