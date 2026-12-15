---
title: Thicker lamellae
description: The same cell imaged as lamellae from 25 to 800 nm thick, all centered on one mid-plane.
---

```{figure} ../assets/figures/thickness-sweep.jpg
:label: fig-sweep
:alt: Images of the benchmark cell for lamellae from 25 to 800 nm thick

The same 100 nm field for six lamella thicknesses. Absorptive multislice, 300 kV, zero-loss image, 10 mrad aperture, 3 µm underfocus at the mid-plane. A 20 Å Gaussian filter is applied for display only. Errors are always computed from unfiltered images.
```

Six lamellae, 25, 50, 100, 200, 400, and 800 nm thick, are cut from the same model about the same mid-plane. The objects on the mid-plane are in every image, so a change between images comes from thickness alone.

```{figure} ../assets/figures/nested-lamellae.png
:label: fig-nested
:alt: Six nested lamellae about one mid-plane
:width: 45%

The lamellae are nested about one mid-plane. Drawn to scale along the beam.
```

## Electrons left in the image

The energy filter removes electrons that lost energy, and the aperture stops electrons scattered to high angles. What is left is the zero-loss image. Its mean intensity ⟨I⟩ falls with lamella thickness $t$ as

$$
\langle I \rangle = e^{-t/L}, \qquad \frac{1}{L} = \frac{1}{L_\mathrm{in}} + \frac{1}{L_\mathrm{out}},
$$

where $L$ is the decay length of the zero-loss image, $L_\mathrm{in}$ is the mean distance between energy losses that the filter removes, and $L_\mathrm{out}$ is the mean distance between elastic scattering events outside the aperture. The benchmark uses $L_\mathrm{in}$ = 395 nm, measured by @rice2018 for a 15 eV slit, and gives $L$ = 280 nm. The intensity of an image can be used in reverse, to measure the thickness of the ice [@rice2018; @brown2022].

| Lamella thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| Incident electrons left in the zero-loss image | 91% | 84% | 70% | 49% | 24% | 5.7% |

## The whole sweep

```{figure} ../assets/figures/thickness-movie.mp4
:label: fig-movie
:alt: Movie of the benchmark cell from 25 to 800 nm thick, without noise and with the shot noise of one tilt

31 thicknesses from 25 to 800 nm. Left: no noise. Right: with the shot noise of one tilt, 3 e/Å². A 20 Å Gaussian filter is applied for display only. The movie uses isolated atoms, before the [bonding correction](../sample/mean-inner-potential.md), so its contrast is 5 to 8% higher than in {numref}`fig-sweep` up to 400 nm.
```

## Cost

One run gives every thickness and all five imaging models. It takes about 14 min: 8 min to make the water on 32 CPU threads, and 6 min on one NVIDIA L40S GPU. The 31 thicknesses of the movie took 6 min with the water already made.
