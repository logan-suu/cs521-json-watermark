# Correctness and Error Analysis

| Method | Level | Records | JSON Valid | Schema Valid | Whole-Record Acc | Field Acc | Noncanonical Correct | Errors |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| entropy_kgw | medium | 930 | 930 | 930 | 0.805 (749/930) | 0.937 (5575/5952) | 372 | alias_wrong_class:33, business_field_error:13, multiple_field_errors:135 |
| entropy_kgw | strong | 930 | 930 | 930 | 0.851 (791/930) | 0.945 (5626/5952) | 0 | alias_wrong_class:11, business_and_alias_inconsistent:5, multiple_field_errors:123 |
| entropy_kgw | weak | 930 | 930 | 930 | 0.788 (733/930) | 0.930 (5535/5952) | 527 | alias_wrong_class:31, business_field_error:8, multiple_field_errors:158 |
| kgw | medium | 930 | 930 | 930 | 0.802 (746/930) | 0.936 (5572/5952) | 381 | alias_wrong_class:32, business_field_error:14, multiple_field_errors:138 |
| kgw | strong | 930 | 930 | 930 | 0.840 (781/930) | 0.943 (5610/5952) | 0 | alias_wrong_class:19, business_and_alias_inconsistent:7, multiple_field_errors:123 |
| kgw | weak | 930 | 930 | 930 | 0.769 (715/930) | 0.925 (5507/5952) | 511 | alias_wrong_class:31, business_field_error:13, multiple_field_errors:171 |
| no_watermark | medium | 450 | 450 | 450 | 0.791 (356/450) | 0.932 (2684/2880) | 178 | alias_wrong_class:18, business_field_error:6, multiple_field_errors:70 |
| no_watermark | strong | 450 | 450 | 450 | 0.856 (385/450) | 0.945 (2721/2880) | 0 | business_and_alias_inconsistent:1, multiple_field_errors:64 |
| no_watermark | weak | 450 | 450 | 450 | 0.798 (359/450) | 0.936 (2696/2880) | 234 | alias_wrong_class:14, business_field_error:4, multiple_field_errors:73 |

## Per-Family Breakdown

| Family | Method | Level | Whole-Record Acc | Field Acc | Errors |
| --- | --- | --- | ---: | ---: | --- |
| account_mixed | entropy_kgw | medium | 0.672 (125/186) | 0.901 (1006/1116) | business_field_error:12, multiple_field_errors:49 |
| account_mixed | entropy_kgw | strong | 0.747 (139/186) | 0.916 (1022/1116) | multiple_field_errors:47 |
| account_mixed | entropy_kgw | weak | 0.661 (123/186) | 0.896 (1000/1116) | alias_wrong_class:2, business_field_error:8, multiple_field_errors:53 |
| account_mixed | kgw | medium | 0.672 (125/186) | 0.901 (1006/1116) | business_field_error:12, multiple_field_errors:49 |
| account_mixed | kgw | strong | 0.747 (139/186) | 0.916 (1022/1116) | multiple_field_errors:47 |
| account_mixed | kgw | weak | 0.661 (123/186) | 0.896 (1000/1116) | alias_wrong_class:2, business_field_error:8, multiple_field_errors:53 |
| account_mixed | no_watermark | medium | 0.667 (60/90) | 0.900 (486/540) | business_field_error:6, multiple_field_errors:24 |
| account_mixed | no_watermark | strong | 0.744 (67/90) | 0.915 (494/540) | multiple_field_errors:23 |
| account_mixed | no_watermark | weak | 0.656 (59/90) | 0.894 (483/540) | alias_wrong_class:1, business_field_error:4, multiple_field_errors:26 |
| incident_multi | entropy_kgw | medium | 0.801 (149/186) | 0.935 (1043/1116) | alias_wrong_class:3, multiple_field_errors:34 |
| incident_multi | entropy_kgw | strong | 0.801 (149/186) | 0.935 (1043/1116) | business_and_alias_inconsistent:5, multiple_field_errors:32 |
| incident_multi | entropy_kgw | weak | 0.774 (144/186) | 0.923 (1030/1116) | multiple_field_errors:42 |
| incident_multi | kgw | medium | 0.796 (148/186) | 0.934 (1042/1116) | alias_wrong_class:2, multiple_field_errors:36 |
| incident_multi | kgw | strong | 0.774 (144/186) | 0.928 (1036/1116) | alias_wrong_class:7, business_and_alias_inconsistent:7, multiple_field_errors:28 |
| incident_multi | kgw | weak | 0.704 (131/186) | 0.898 (1002/1116) | multiple_field_errors:55 |
| incident_multi | no_watermark | medium | 0.678 (61/90) | 0.893 (482/540) | alias_wrong_class:2, multiple_field_errors:27 |
| incident_multi | no_watermark | strong | 0.700 (63/90) | 0.902 (487/540) | business_and_alias_inconsistent:1, multiple_field_errors:26 |
| incident_multi | no_watermark | weak | 0.722 (65/90) | 0.907 (490/540) | multiple_field_errors:25 |
| order_flat | entropy_kgw | medium | 0.672 (125/186) | 0.876 (652/744) | alias_wrong_class:30, multiple_field_errors:31 |
| order_flat | entropy_kgw | strong | 0.785 (146/186) | 0.907 (675/744) | alias_wrong_class:11, multiple_field_errors:29 |
| order_flat | entropy_kgw | weak | 0.624 (116/186) | 0.848 (631/744) | alias_wrong_class:27, multiple_field_errors:43 |
| order_flat | kgw | medium | 0.672 (125/186) | 0.876 (652/744) | alias_wrong_class:30, multiple_field_errors:31 |
| order_flat | kgw | strong | 0.774 (144/186) | 0.903 (672/744) | alias_wrong_class:12, multiple_field_errors:30 |
| order_flat | kgw | weak | 0.624 (116/186) | 0.848 (631/744) | alias_wrong_class:27, multiple_field_errors:43 |
| order_flat | no_watermark | medium | 0.689 (62/90) | 0.889 (320/360) | alias_wrong_class:16, multiple_field_errors:12 |
| order_flat | no_watermark | strong | 0.889 (80/90) | 0.944 (340/360) | multiple_field_errors:10 |
| order_flat | no_watermark | weak | 0.667 (60/90) | 0.869 (313/360) | alias_wrong_class:13, multiple_field_errors:17 |
| shipment_items | entropy_kgw | medium | 0.962 (179/186) | 0.965 (1974/2046) | business_field_error:1, multiple_field_errors:6 |
| shipment_items | entropy_kgw | strong | 0.968 (180/186) | 0.965 (1974/2046) | multiple_field_errors:6 |
| shipment_items | entropy_kgw | weak | 0.968 (180/186) | 0.965 (1974/2046) | multiple_field_errors:6 |
| shipment_items | kgw | medium | 0.957 (178/186) | 0.965 (1974/2046) | business_field_error:2, multiple_field_errors:6 |
| shipment_items | kgw | strong | 0.968 (180/186) | 0.965 (1974/2046) | multiple_field_errors:6 |
| shipment_items | kgw | weak | 0.941 (175/186) | 0.965 (1974/2046) | business_field_error:5, multiple_field_errors:6 |
| shipment_items | no_watermark | medium | 0.967 (87/90) | 0.964 (954/990) | multiple_field_errors:3 |
| shipment_items | no_watermark | strong | 0.967 (87/90) | 0.964 (954/990) | multiple_field_errors:3 |
| shipment_items | no_watermark | weak | 0.978 (88/90) | 0.976 (966/990) | multiple_field_errors:2 |
| ticket_nested | entropy_kgw | medium | 0.919 (171/186) | 0.968 (900/930) | multiple_field_errors:15 |
| ticket_nested | entropy_kgw | strong | 0.952 (177/186) | 0.981 (912/930) | multiple_field_errors:9 |
| ticket_nested | entropy_kgw | weak | 0.914 (170/186) | 0.968 (900/930) | alias_wrong_class:2, multiple_field_errors:14 |
| ticket_nested | kgw | medium | 0.914 (170/186) | 0.966 (898/930) | multiple_field_errors:16 |
| ticket_nested | kgw | strong | 0.935 (174/186) | 0.974 (906/930) | multiple_field_errors:12 |
| ticket_nested | kgw | weak | 0.914 (170/186) | 0.968 (900/930) | alias_wrong_class:2, multiple_field_errors:14 |
| ticket_nested | no_watermark | medium | 0.956 (86/90) | 0.982 (442/450) | multiple_field_errors:4 |
| ticket_nested | no_watermark | strong | 0.978 (88/90) | 0.991 (446/450) | multiple_field_errors:2 |
| ticket_nested | no_watermark | weak | 0.967 (87/90) | 0.987 (444/450) | multiple_field_errors:3 |
