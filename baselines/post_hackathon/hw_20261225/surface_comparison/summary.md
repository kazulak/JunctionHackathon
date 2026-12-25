# Sweep Comparison

## Per-Round Fits

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2. Postselected series are excluded (their kept fraction changes with r).

| Label | Basis | Fit points | Error per round | 1-sigma | Amplitude A | Excluded points | Note |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| feedforward | memory_x | 2 | 0.0615433 | 0.00375388 | 1.02405 | 0 |  |
| feedforward | memory_z | 2 | 0.0666486 | 0.00413507 | 1.02918 | 0 |  |
| feedforward_predicted | memory_x | 2 | 0.0594602 | 0.00069769 | 1.05003 | 0 |  |
| feedforward_predicted | memory_z | 2 | 0.0549207 | 0.000634783 | 1.05006 | 0 |  |
| merged | memory_x | 2 | 0.0525251 | 0.00295212 | 1.0671 | 0 |  |
| merged | memory_z | 2 | 0.0460425 | 0.00267388 | 1.03534 | 0 |  |
| merged_predicted | memory_x | 2 | 0.0423505 | 0.000494705 | 1.03201 | 0 |  |
| merged_predicted | memory_z | 2 | 0.0395807 | 0.000463556 | 1.03267 | 0 |  |
| separate | memory_x | 2 | 0.043992 | 0.00278455 | 0.975861 | 0 |  |
| separate | memory_z | 2 | 0.0493128 | 0.0030398 | 0.992928 | 0 |  |
| separate_predicted | memory_x | 2 | 0.0435213 | 0.000505964 | 1.03475 | 0 |  |
| separate_predicted | memory_z | 2 | 0.0392765 | 0.000461719 | 1.03064 | 0 |  |

## Sweep Rows

| Label | Basis | Rounds | LER | 68% Wilson interval | Per-round LER | Mean detector rate | Kept fraction | Failures | Shots |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| feedforward | memory_x | 1 | 0.051 | 0.0463–0.05615 | 0.051 | 0.104625 | 1 | 102 | 2000 |
| feedforward | memory_x | 9 | 0.343 | 0.3325–0.3537 | 0.0603842 | 0.198236 | 1 | 686 | 2000 |
| feedforward | memory_z | 1 | 0.054 | 0.04917–0.05928 | 0.054 | 0.117688 | 1 | 108 | 2000 |
| feedforward | memory_z | 9 | 0.358 | 0.3474–0.3688 | 0.065262 | 0.201104 | 1 | 716 | 2000 |
| feedforward_predicted | memory_x | 1 | 0.03742 | 0.03658–0.03828 | 0.03742 | 0.107955 | 1 | 1871 | 50000 |
| feedforward_predicted | memory_x | 9 | 0.332 | 0.3299–0.3341 | 0.0570639 | 0.173544 | 1 | 16600 | 50000 |
| feedforward_predicted | memory_z | 1 | 0.03264 | 0.03185–0.03344 | 0.03264 | 0.107093 | 1 | 1632 | 50000 |
| feedforward_predicted | memory_z | 9 | 0.31576 | 0.3137–0.3178 | 0.0524992 | 0.173522 | 1 | 15788 | 50000 |
| merged | memory_x | 1 | 0.0225 | 0.01941–0.02606 | 0.0225 | 0.0818125 | 1 | 45 | 2000 |
| merged | memory_x | 9 | 0.3035 | 0.2933–0.3139 | 0.0492845 | 0.171451 | 1 | 607 | 2000 |
| merged | memory_z | 1 | 0.03 | 0.02641–0.03406 | 0.03 | 0.082125 | 1 | 60 | 2000 |
| merged | memory_z | 9 | 0.283 | 0.273–0.2932 | 0.0442873 | 0.167278 | 1 | 566 | 2000 |
| merged_predicted | memory_x | 1 | 0.0277 | 0.02698–0.02844 | 0.0277 | 0.0941925 | 1 | 1385 | 50000 |
| merged_predicted | memory_x | 9 | 0.26734 | 0.2654–0.2693 | 0.0407454 | 0.150723 | 1 | 13367 | 50000 |
| merged_predicted | memory_z | 1 | 0.02454 | 0.02386–0.02524 | 0.02454 | 0.0911325 | 1 | 1227 | 50000 |
| merged_predicted | memory_z | 9 | 0.2542 | 0.2523–0.2562 | 0.0379333 | 0.151189 | 1 | 12710 | 50000 |
| separate | memory_x | 1 | 0.055 | 0.05012–0.06032 | 0.055 | 0.102437 | 1 | 110 | 2000 |
| separate | memory_x | 9 | 0.287 | 0.277–0.2972 | 0.0452284 | 0.173424 | 1 | 574 | 2000 |
| separate | memory_z | 1 | 0.0525 | 0.04773–0.05771 | 0.0525 | 0.12325 | 1 | 105 | 2000 |
| separate | memory_z | 9 | 0.305 | 0.2948–0.3154 | 0.0496681 | 0.168229 | 1 | 610 | 2000 |
| separate_predicted | memory_x | 1 | 0.02766 | 0.02694–0.0284 | 0.02766 | 0.0939575 | 1 | 1383 | 50000 |
| separate_predicted | memory_x | 9 | 0.27204 | 0.2701–0.274 | 0.0417856 | 0.150947 | 1 | 13602 | 50000 |
| separate_predicted | memory_z | 1 | 0.02516 | 0.02447–0.02587 | 0.02516 | 0.0921675 | 1 | 1258 | 50000 |
| separate_predicted | memory_z | 9 | 0.25322 | 0.2513–0.2552 | 0.037729 | 0.150675 | 1 | 12661 | 50000 |
