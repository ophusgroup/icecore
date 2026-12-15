% Made by scripts/make_figures.py from the JSON files in talk/synthesis. Do not edit.

:::{div}
:class: ice-grid
<table>
<tr><th>Shortcut</th><th>Compute, one L40S</th><th>Error, 20 Å shapes</th><th>7 Å helices, sheets</th><th>3 Å side chains</th><th>One tomogram, under 10%</th><th>Average of N, under 10% / N</th></tr>
<tr><td>0.35 Å pixels at k = 0.95</td><td>2× faster</td><td>&lt;0.01%</td><td>&lt;0.01%</td><td>&lt;0.01%</td><td class="t3">Yes</td><td class="t3">Yes</td></tr>
<tr><td>80 Å slices, not 2.5 Å</td><td>3× faster</td><td>0.8%</td><td>1.1%</td><td>5.8%</td><td class="t3">Yes</td><td class="t0">No</td></tr>
<tr><td>Surrogate bulk water</td><td>≈15% less, −2 min CPU</td><td>1.5%</td><td>1.2%</td><td>0.2%</td><td class="t3">Yes</td><td class="t1">Not tested</td></tr>
<tr><td>United-atom hydrogen*</td><td>explicit H: ≈17% more</td><td>0.2%</td><td>0.8%</td><td>1.3%</td><td class="t3">Yes</td><td class="t0">No</td></tr>
<tr><td>1 Å pixels with add-back</td><td>5.6× faster</td><td>4.5%</td><td>4.4%</td><td><strong>lost</strong></td><td class="t1">Not side chains</td><td class="t0">No</td></tr>
<tr><td>Static tilt, not 10 frames*</td><td>≈6× faster</td><td>0.5%</td><td>4.0%</td><td><strong>23%</strong></td><td class="t1">Not side chains</td><td class="t0">No</td></tr>
<tr><td>No charged residues</td><td>charges: ≈4% more</td><td>5.5%</td><td>2.6%</td><td>0.3%</td><td class="t0">No, saves ≈4%</td><td class="t0">No</td></tr>
<tr><td>Same water every tilt*</td><td>≈3× faster</td><td><strong>22%</strong></td><td><strong>27%</strong></td><td><strong>44%</strong></td><td class="t0">No</td><td class="t0">No</td></tr>
<tr><td>Continuum water</td><td>−2 min CPU</td><td><strong>19%</strong></td><td><strong>21%</strong></td><td><strong>38%</strong></td><td class="t0">No</td><td class="t0">No</td></tr>
<tr><td>Projection, not multislice</td><td>≈22× faster</td><td><strong>30%</strong></td><td><strong>43%</strong></td><td><strong>110%</strong></td><td class="t0">No</td><td class="t0">No</td></tr>
</table>
:::
