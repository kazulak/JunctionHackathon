# Error versus distance

Error per round is a fit over the round counts. Suppression is the ratio to the next smaller distance.

| Basis | Distance | Error per round | Std. error | Suppression | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_z | 3 | 0.003717 | 6.18e-05 |  |  |
| memory_z | 5 | 0.0006633 | 6.845e-05 | 5.604 |  |
| memory_z | 7 | 0.0001009 | 8.654e-06 | 6.576 | too few errors to fit the amplitude; fixed to 1 |
| memory_z | 9 | 1.852e-05 | 3.705e-06 | 5.446 | too few errors to fit the amplitude; fixed to 1 |
| memory_x | 3 | 0.003724 | 6.194e-05 |  |  |
| memory_x | 5 | 0.0007438 | 6.688e-05 | 5.007 |  |
| memory_x | 7 |  |  |  | saturated: amplitude at its bound, the points do not follow an exponential decay |
| memory_x | 9 | 1.185e-05 | 2.964e-06 |  | too few errors to fit the amplitude; fixed to 1 |
