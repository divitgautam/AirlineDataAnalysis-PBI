# Performance Analyzer (Power BI Desktop)

| Page | Load | Whole page ms | Visuals | Extra redraws |
|---|---|---|---|---|
| network | open | 980 | 17 | 0 |
| network | refresh | 437 | 17 | 0 |
| trends | open | 984 | 16 | 18 |
| trends | refresh | 611 | 16 | 0 |
| kpi_rask | open | 861 | 16 | 0 |
| kpi_rask | refresh | 428 | 16 | 0 |
| insights | open | 651 | 12 | 0 |
| insights | refresh | 346 | 12 | 0 |
| forecast | open | 894 | 15 | 0 |
| forecast | refresh | 429 | 15 | 0 |

| Page | Load | Slowest visuals | Total ms | DAX | Draw | Waiting |
|---|---|---|---|---|---|---|
| network | open | hdr_sub | 924 | 24 | 357 | 543 |
| network | open | hdr_title | 918 | 54 | 346 | 518 |
| network | open | ftr_text | 794 | 6 | 430 | 358 |
| network | refresh | hdr_sub | 386 | 14 | 139 | 233 |
| network | refresh | hdr_title | 383 | 36 | 128 | 219 |
| network | refresh | map_routes | 320 | 43 | 28 | 249 |
| trends | open | hdr_title | 909 | 25 | 280 | 604 |
| trends | open | hero_gap | 806 | 15 | 126 | 665 |
| trends | open | kpi_1 | 806 | 32 | 122 | 652 |
| trends | refresh | ftr_text | 517 | 13 | 191 | 313 |
| trends | refresh | hdr_title | 505 | 20 | 174 | 311 |
| trends | refresh | kpi_1 | 435 | 24 | 54 | 357 |
| kpi_rask | open | hdr_title | 766 | 23 | 336 | 407 |
| kpi_rask | open | kpi_2 | 709 | 38 | 64 | 607 |
| kpi_rask | open | kpi_3 | 709 | 56 | 60 | 593 |
| kpi_rask | refresh | hdr_title | 345 | 26 | 109 | 210 |
| kpi_rask | refresh | hero_plane | 299 | 23 | 29 | 247 |
| kpi_rask | refresh | kpi_1 | 299 | 22 | 22 | 255 |
| insights | open | hdr_title | 568 | 2 | 237 | 329 |
| insights | open | hero_evidence | 461 | 0 | 102 | 359 |
| insights | open | city_check | 459 | 0 | 98 | 361 |
| insights | refresh | ftr_text | 283 | 4 | 77 | 202 |
| insights | refresh | hero_evidence | 245 | 0 | 24 | 221 |
| insights | refresh | city_check | 243 | 0 | 23 | 220 |
| forecast | open | ftr_text | 772 | 7 | 334 | 431 |
| forecast | open | hdr_title | 763 | 22 | 321 | 420 |
| forecast | open | hero_fan | 605 | 73 | 96 | 436 |
| forecast | refresh | ftr_text | 327 | 9 | 85 | 233 |
| forecast | refresh | hdr_title | 324 | 15 | 76 | 233 |
| forecast | refresh | hero_fan | 313 | 49 | 23 | 241 |
