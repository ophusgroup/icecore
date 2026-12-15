---
title: Scoring and the pass line
description: How an approximation is scored against the shot noise of one tilt, and why averages need a stricter limit.
---

```{figure} ../assets/figures/shot-noise.png
:label: fig-shot-noise
:alt: Shot noise power against thickness, and noise power of an average against the number of particles

Left: shot noise power of one tilt grows as $\exp(t/L)$ with lamella thickness $t$, where $L$ = 280 nm is the decay length of the zero-loss image. Right: averaging $N$ particles divides the noise power by $N$. A model error that is the same in every particle stays.
```

## The score

For each approximation we simulate the image, subtract the reference image, and take the power spectrum of the difference, averaged over a resolution band. We divide by the shot noise power of one tilt, $1/(D\langle I \rangle)$, with dose $D$ = 3 e/Å² and mean zero-loss intensity $\langle I \rangle$. An error of 100% of the shot noise of one tilt adds as much noise power as the counting statistics already do.

The reference is absorptive multislice of atomic proteins in atomic water, our most complete model. It is not experiment.

Each band spans a factor of 1.25 on either side of its name. The features are those described by @pintilie2021, @casanal2019, and @baker2007.

| Band | Range | What it shows |
|---|---|---|
| 20 Å shapes | 16 to 25 Å | overall shape, detection of a molecule |
| 7 Å helices, sheets | 5.6 to 8.75 Å | helices as rods, sheets as plates |
| 3 Å side chains | 2.4 to 3.75 Å | side chains, residue register |

```{figure} ../assets/figures/scoring.png
:label: fig-scoring
:alt: Error spectra of four imaging models and errors against thickness

Left: error spectra of four imaging models for a 200 nm lamella. Right: the same errors for 20 Å shapes against thickness, with the shot noise and the pass lines. All powers on the right are relative to the shot noise with no sample.
```

## What a 10% error looks like

```{figure} ../assets/figures/pass-line.jpg
:label: fig-pass-line
:alt: A cell image with shot noise and with model errors of 10, 30 and 100 percent of the shot noise

One 200 nm tilt of the benchmark cell, 50 nm wide, with the shot noise of 3 e/Å², and the same image with a model error of 10%, 30%, and 100% of that shot noise. White noise stands in for the model error. Low-pass filtered at 10 Å for display.
```

We propose a pass line at 10% of the shot noise of one tilt. It is a proposal, and the results on this site are also given at 30% and 100%.

If the error acts like added noise, its power adds to the power of the shot noise. Averaging $N$ particles lowers the noise power as 1 / $N$, so the signal-to-noise ratio grows as √$N$. With a model error of 10% of the shot noise, we need 10% more particles to reach the same resolution. For one tomogram, the same error is like a 9% lower dose:

| Error, % of the shot noise of one tilt | 10% | 30% | 100% |
|---|---|---|---|
| particles needed for the same resolution | 1.1× | 1.3× | 2× |
| same as a dose cut of | 9% | 23% | 50% |
| same as a thicker lamella, by | 27 nm | 73 nm | 194 nm |
| an average that reached 3 Å now reaches | 3.03 Å | 3.07 Å | 3.21 Å |
| 17,890 ribosomes in cells at 3.5 Å now reach | 3.55 Å | 3.64 Å | 3.91 Å |

The last two rows use the particle number law of @rosenthal2003. The first of them assumes an image B-factor of 100 Å². The second starts from the ribosome average of @tegunov2021, with 17,890 particles, 3.5 Å, and a B-factor of 86 Å².

## One tomogram or an average

```{figure} ../assets/figures/averages.jpg
:label: fig-averages
:alt: Averages of 1, 100 and 10,000 proteasome images, and their difference from an approximate model

Top: a 20S proteasome as one image, and as an average of 100 and 10,000, with the shot noise of one tilt behind 100 nm of ice. Bottom: the same images minus an approximate model with one bead per residue, each on its own gray scale. For one particle the model error is hidden in the noise. In the average the noise is gone and the model error is left.
```

An error either differs in every particle and averages out, or is the same in every particle and stays in the average. Shot noise and solvent noise are of the first kind. Most errors of a model are of the second kind. Both uses follow one rule: model errors should be less than 10% of the noise that is left.

| Use | Noise that is left | Pass line |
|---|---|---|
| one tomogram, cell structure | shot noise of one tilt | 10% of the shot noise of one tilt |
| average of $N$ particles | 1 / $N$ of it | 10% / $N$ |

In amplitude, 10% / $N$ in power is about 32% / √$N$.

The bead model in {numref}`fig-averages` has an error of 1.1% of the shot noise of one tilt for 7 Å helices, its worst band. That is far below the line for one tomogram, and passes only for averages of up to 9 particles.

## Settings

Every benchmark number on this site uses these settings unless it says otherwise.

| Setting | Value |
|---|---|
| Voltage | 300 kV, wavelength λ = 0.0197 Å |
| Dose per tilt | 3 e/Å² |
| Defocus | 3 µm underfocus at the mid-plane |
| Spherical aberration $C_s$ | 2.7 mm |
| Objective aperture | 10 mrad, which is 70 µm on a Krios |
| Energy slit | 15 eV, $L_\mathrm{in}$ = 395 nm |
| Illumination | coherent |
| Field and pixels | 100 × 100 nm, 4096² pixels of 0.244 Å |
| Slices | 2.5 Å |
| Atoms | Kirkland scattering factors with a [bonding correction](../sample/mean-inner-potential.md) |
| Times | one NVIDIA L40S GPU (46 GB) and 32 CPU threads |
