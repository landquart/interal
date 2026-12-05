"""Opt-in registry for checksum-approved development formation packets."""
import json
from hashlib import sha256
from pathlib import Path
from integrate_stage643_development_ledger import cap_from_base

APPROVED = {
 '899c48b23cc3d0e233bbf04f9310afd955184d2a3b53137d3543b218287cf08e': frozenset(f"et11:membership:{n}" for n in (5711,3706,3707,3669,3723,5735,5766,5805,7010,11213,11928,11936,12428,12443,1636,1637,114,48,98,47,95,3111,3122,3131)),
 'd4d4f698b05b6a8d2f5a18492974ca324600322687f513af859d22343d96efd9': frozenset(f"et11:membership:{n}" for n in (5733,5746,5784,1089,1307,1392,3226,3236,3219,3671,3702,7071,7089,7099,7109,10158,10170,7004)),
 '9b7e629b51a70124bdf8c377d4a24a885805212de2da4859e769bf9131c9d81e': frozenset(f"et11:membership:{n}" for n in (3666,3721,3701,3748,10047,10055,11137,11138,11155,11156,11184,11185,11199,3148,3150)),
 '8b631eca9771c404b26c3725738951e29b6319e31be6873306cabe6aa9ebfcef': frozenset(f"et11:membership:{n}" for n in (11858,11888,1914,1930,1936,1943,10125,10157,4246,4259,9720,5599,5629,5614,5646,9943,9970,67,102,24,72,65,3350,3361,46,62,294,314,10705,10726,10753,107,43,76)),
 '519f3cf1bec3c8caedd8e6572a73eb017c441addbe83b5075e040620b2f620fb': frozenset(f"et11:membership:{n}" for n in (386,410,9948,9975,9947,9955,9962,9988,2860,2885,2895,5755,5793,5713,5748,5786,864,878,11841,10176,12490,12503)),
 'd35e8e4d946af3ddc513e4788ac1e4a76249c72ceda02c98210574e23399b29e': frozenset(f"et11:membership:{n}" for n in (12809,12810,12833,12843,12862,10026,10052,10038,10053,9146,9178,9198,9217,9210,9159,9200,5704,5706,10713,10758,11736,15,35,79,109,3137,3159,3181,3170,3146,10142,10154,10123,10155,11759,11787,11806)),
 'a690dbf9c878f4b90d0c3e6911bc8d88d689f35cfcfd05a3f239b858e5a73247': frozenset(f"et11:membership:{n}" for n in (3935,3941,3970,5832,5840,5848,181,209,223,235,8,60,8552,8556,4521,4531,2571,7624,7639,7681,857,869,884,12529,12545,12534,12550,1639,526)),
 '4c6c6a695c9681fda83ad960752dc7825b0e07602db6f593e3a16e36e1d75b16': frozenset(f"et11:membership:{n}" for n in (5319,5328,5346,5355,5321,5339,5357,5322,5340,5349,5373,5406,5400,5422,17,55,73,88,20,63,81,8023,8037,8045,8053,8058,8024,8038,8052,3228,3238,3081,3100,390,435,351,394,6127,6150,6172,12450,12462)),
 'b71e7ec4e1fff7c8363f6cbbe4472ddaf0e17d87091c301af9f27f6c9b3d2766': frozenset(f"et11:membership:{n}" for n in (10898,10922,10935,9706,831,5377,5388,5412,5423,3328,3356,3381,12531,12547,1219,1350,10419,402,447,6975,6959,7088,7108,7653,7655,7683,10961,10978,10987,10962,10993)),
 '5587303118606e8f3de3aa603d1baf6be5635b2e93658d4655f07276ee4bc9a1': frozenset(f"et11:membership:{n}" for n in (12774,1800,1813,1832,3369,4621,4629,4641,4642,5206,5216,5270,7062,7688,7689,7727,886)),
 '3571fadabc0d8101c1caa978ba93c036349ab7c409016705ba43fb06ab2250a7': frozenset(f"et11:membership:{n}" for n in (4630,4631,10815,2670,7618,10084,10094,2688,8506,8528,3759,3738,3651,3674,3679,3714,3996,4535,4600,4608,4627,12579,12593,6052,6014,6035,7617,7646,10091,10035,10042,10049,6942,6129,6151,470)),
 '839162bf9e6eb07919ceb84a26050180799f0c5b07013ee399941f80f63f1f08': frozenset(f"et11:membership:{n}" for n in (940,1842,2694,5272,1370,932,795,867,12337,1376,11793,8840,10182,10670,1360)),
 'dc2232c5dfe0247e606ca7486e32c50a535473f053450268343be0e2210c4e63': frozenset(f"et11:membership:{n}" for n in (11990,12012,12022,3281,3307,10063,10086,10096,11779,11798,7096,7106,7119,12475,12507,12506,12523,818,875,10892,10943,7049,7056,12839,12859,4208,4261,4240,4253,4266,2527,11845,11877,11879,11916,9238,9301,9139,9211,9647,9676,9703,9704,9712,9732,9743,9754,11856,11898,10443,1034,1043,11884,11922,11991,12032,12351,12367,12406,4620,4636,2453,2482,2485,2521,2858,2901,3106,3128,9579,9586,10664,10690,10899,10936,12259,12283,10969,11043,12504,12521,12629,12655,5587,5648,2465,2493,2511,4376,4387,4247,4260,10403,10425,11005,11020)),
 'c53c82d0f963d690ba85709b24ebb56d9f7eaff919df4d5271341d83b2750e99': frozenset(f"et11:membership:{n}" for n in (3317,3280)),
 '84d0fb3f311f440bb11ef9c204b64737a63fb3b7d8d9b0896ed9f4393b906b1d': frozenset(f"et11:membership:{n}" for n in (301,317,693,756,762,764,768,788,801,806,815,882,977,1538,1548,1606,1715,1737,2693,3078,3089,3422,3435,3765,3777,3995,4113,4130,4501,4519,5205,5215,5226,5257,5277,5787,6061,6064,6977,8513,8514,10228,10414,10421,10433,11009,11464,12480,12634,12699,763,777,804,935,1612,1629,2679,3063,3402,3427,3439,4419,4447,4462,4454,4460,5714,5749,7725,8077,8609,10220,10793,11135)),
 '2f7cf0e4f21eff5d22e7314805115ee765ae777391281003762efb92d97e27a1': frozenset(f"et11:membership:{n}" for n in (3272,6740,8087,1761,7734)),
 '1474a0d52de0f3cefca64629fd64a09bc273ef15b917dbe8e45a1c19ce709b0b': frozenset(f"et11:membership:{n}" for n in (2456,2458,2460,3297,1143,1194,1314,1323,9562,10070,10630,10643,10970,12145,12147,12149,12154,12198,12231,988,990,991,998,1006,12482,12613,12811)),
 '5fc900fe9287c2140767f55eaede2d02c1c29946d556b6041e96a350763db5ba': frozenset(f"et11:membership:{n}" for n in (1387,1763,4507,4945,8589,9650,4506)),
 '921fdc2b6ab9051f49a93f3b379a31a76b9e7a392339e865d52c975d7dd989ac': frozenset(f"et11:membership:{n}" for n in (1544,1611,1656,1751,1752,1758,1762,1769,2872,2891,3271,3686,3687,3730,3731,4206,4345,4360,4346,4352,4385,4395,4396,4503,4541,4545,4522,4525,4528,4937,5259,5260,5311,5409,5814,6051,6179,6180,6185,7736,811,8585,8597,8603,8623,8836,938,9645,9977,10439,11988,12000,12495,12556,12557,1386,1603,5817,6965,7717)),
 '0ce3a1e0fe59d4dab702e564c99ed643d5d33177abfb5fb787d9b86c00dd5bb0': frozenset(f"et11:membership:{n}" for n in (122,155,163,308,349,838,1168,1178,1193,1207,1385,1551,1558,1559,1624,1716,1722,1724,1803,2887,3110,3339,3933,3936,3974,3978,3979,3989,3991,3992,3998,4347,4402,4407,4410,4415,4471,4489,4500,4984,5190,5289,5379,5584,5586,5589,5820,5821,6007,6009,6010,6012,6042,6045,6056,6143,6963,6971,6979,7073,7074,7075,7077,7105,7112,7461,7486,7728,7914,7980,7997,8081,8096,8097,8304,8309,8519,8572,8583,8584,8590,8591,8808,8814,9242,9245,9250,9254,9296,9644,9651,9652,9678,9689,9713,9953,9980,10537,10642,10692,11485,11854,11870,12355,12377,12410,12767,12799,12818)),
 '5f50b1bff14b99cb33f7bc020448828afa419ac76d8b4c983fb5119052d2ee66': frozenset(f"et11:membership:{n}" for n in (179,307,417,438,839,850,1397,1560,1602,1618,1619,1643,3276,3420,3798,3980,3993,5240,6032,6046,7055,7473,7475,7491,7493,7744,7907,7967,8009,8580,8626,9693,10240,10560,11189,11197,12384,12783,12798)),
 'eba9c8fe0c49d4da63b8cc4a8f3dae6d3eac6814c108b01ac9cab986b588b23c': frozenset(f"et11:membership:{n}" for n in (127,140,145,154,172,265,268,280,281,292,326,343,350,356,359,418,439,478,494,525,668,692,702,730,735,741,746,749,753,767,781,790,792,803,807,810,812,820,823,826,837,841,842,851,854,855,880,881,883,890,893,894,895,897,898,899,975,984,985,987,995,1016,1017,1036,1063,1085,1110,1134,1171,1186,1187,1189,1255,1276,1320,1321,1322,1343,1372,1380,1391,1598,1605,1793,1801,1807,1812,1831,1840,1843,1844,1922,1931,2523,2666,2668,2678,2682,2686,2689,2703,2705,2712,2760,2865,2881,3033,3047,3049,3054,3056,3057,3060,3087,3109,3112,3117,3127,3129,3130,3136,3139,3175,3180,3233,3268,3269,3270,3285,3309,3318,3395,3400,3404,3408,3410,3411,3412,3423,3445,3447,3448,3451,3461,3538,3547,3564,3650,3658,3660,3688,3693,3694,3708,3713,3732,3768,3796,3940,3944,3946,3953,3973,3985,3988,4009,4010,4269,4308,4393,4414,4441,4446,4455,4456,4461,4467,4470,4472,4476,4532,4607,4946,5227,5237,5238,5242,5264,5398,5689,5747,5765,5767,5785,5824,6004,6006,6011,6021,6022,6024,6037,6040,6041,6043,6044,6050,6054,6069,6070,6132,6159,6715,6732,6752,6961,6966,6969,6974,6976,6983,6986,7045,7051,7052,7058,7059,7060,7065,7067,7069,7087,7455,7456,7467,7468,7472,7485,7489,7490,7492,7494,7645,7669,7698,7702,7705,7706,7707,7708,7715,7716,7724,7730,7733,7739,7740,7741,7742,7900,7911,7928,7929,7945,7966,7978,7992,7999,8008,8011,8018,8067,8068,8088,8092,8099,8100,8321,8330,8339,8356,8384,8486,8502,8525,8533,8551,8569,8582,8595,8620,8621,8629,8853,9185,9205,9219,9221,9276,9278,9307,9309,9679,9996,9999,10017,10168,10245,10247,10434,10450,10457,10528,10540,10559,10634,10645,10657,10659,10665,10684,10784,10792,10801,10818,10841,10868,10975,11004,11033,11034,11134,11164,11167,11188,11202,11209,11210,11211,11214,11220,11266,11300,11442,11465,11467,11479,11704,11753,11762,11767,11815,11827,11892,11904,11920,11923,12001,12021,12027,12030,12158,12166,12167,12183,12228,12240,12260,12275,12287,12296,12298,12308,12309,12313,12314,12329,12333,12342,12347,12372,12389,12390,12403,12404,12411,12413,12414,12415,12423,12449,12452,12459,12470,12473,12481,12489,12502,12536,12539,12546,12551,12610,12616,12625,12651,12652,12681,12698,12732,12744,12748,12749,12762,12763,12766,12768,12769,12776,12778,12781,12784,12785,12789,12790,12793,12794,12801,12803,12805,12807,12819,12838,12868,12869,12887,12888)),
 'b72b6be36e6a0b3d298c99314c47670585750d61397859e134f813ba6cb77c50': frozenset(f"et11:membership:{n}" for n in (694,737,742,747,752,780,787,833,834,872,957,962,966,973,979,1081,1083,1087,1609,1621,2499,2510,2564,2565,2566,2695,2696,2697,2698,3079,3080,3088,3113,3230,3253,3298,3544,3560,3577,3786,4003,4005,4006,4371,4373,4603,5583,5585,5594,5695,6718,6729,6735,6739,6745,6749,6755,7659,7666,8084,8085,8089,8090,8314,8807,9194,9674,9675,10087,10391,10395,10426,10428,10435,10966,10973,10974,11010,11011,11019,11186,11194,11461,11751,11752,11763,11801,11803,12026,12448,12451,12525,12611,12612,12615,12638,12639,12648,12752,12821)),
 '1f5ba6eea1d6a13f34e4be01ebb107ad4e5092759ff308d5e1eac81fbabfe8bb': frozenset(('et11:membership:489', 'et11:membership:1108', 'et11:membership:2561', 'et11:membership:2734', 'et11:membership:3792', 'et11:membership:5613', 'et11:membership:9578', 'et11:membership:10826', 'et11:membership:12265', 'et11:membership:12267', 'et11:membership:12340', 'et11:membership:12721', 'et11:membership:12808', 'et11:membership:12831', 'et11:membership:12841', 'et11:membership:12848')),
 "b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc":
 frozenset(f"et11:membership:{n}" for n in (10903,11136,11142,11183,12327,12679,12727,12728,12758,1543,1553,1555,1607,1610,1613,1617,1661,2669,2782,4989,5588,5823,6125,6166,7048,7484,7616,7627,7723,7970,7977,7983)),
 "573bf3376fc412faa7226bf08c49852789971250bf6725a0e6fc4df6bef5df2d":
 frozenset(f"et11:membership:{n}" for n in (269,272,1374,3415,4214,5376,5590,5816,7030,7703,10711,10769,11141)),
 '1ab822341908f0350ed0e89e205ed8a587db4ef2cb067028b6cb5c9789358443': frozenset(('et11:membership:10025', 'et11:membership:10031', 'et11:membership:10078', 'et11:membership:10392', 'et11:membership:1154', 'et11:membership:136', 'et11:membership:2733', 'et11:membership:3546', 'et11:membership:358')),
 '629417d718fd1768ef2cd64b93819436d1e67ec682d00dd51d75255568a63807': frozenset(('et11:membership:12200', 'et11:membership:3955', 'et11:membership:3956', 'et11:membership:3959', 'et11:membership:3964', 'et11:membership:3965', 'et11:membership:3967', 'et11:membership:5268', 'et11:membership:5269', 'et11:membership:5271', 'et11:membership:5273', 'et11:membership:5278', 'et11:membership:5283', 'et11:membership:9746')),
 '63821e6b02695bd2202f4976aed5eb859186d6165c934f68601c418d3e4a75e3': frozenset(('et11:membership:10955', 'et11:membership:1771', 'et11:membership:3459', 'et11:membership:3464', 'et11:membership:5005')),
 '801cb6f4c3ca7d31bfa1e11911a701f73900c6cf6d882f84483679f6dbcebccd': frozenset(('et11:membership:4477',)),
 '8468588985ee5c03c3f907c42a33221209baf64e62a543698f39d1cfc08df3d7': frozenset(('et11:membership:1247', 'et11:membership:1248', 'et11:membership:1249', 'et11:membership:1257', 'et11:membership:1261', 'et11:membership:1262', 'et11:membership:1266', 'et11:membership:1268', 'et11:membership:1269', 'et11:membership:1278', 'et11:membership:1292', 'et11:membership:1293', 'et11:membership:383', 'et11:membership:385', 'et11:membership:393', 'et11:membership:397', 'et11:membership:398', 'et11:membership:401')),
 '9ab290b00db50606f2be55b5310d33927550daf378fdc9317324db328796d5c0': frozenset(('et11:membership:2713', 'et11:membership:2714', 'et11:membership:2715', 'et11:membership:2716', 'et11:membership:2778', 'et11:membership:2779')),
 'aa09632c680aae09350e570aa497c06ad77bc27df3a7bda992e741cdfaa92559': frozenset(('et11:membership:10908', 'et11:membership:1155', 'et11:membership:1236', 'et11:membership:23', 'et11:membership:3766', 'et11:membership:3767', 'et11:membership:44', 'et11:membership:482')),
 'c09dddc2353eefac5086344c59c3eec509bc8aa62b045988d0cb18eefdf78ae5': frozenset(('et11:membership:4965', 'et11:membership:4966', 'et11:membership:4970', 'et11:membership:4971', 'et11:membership:683', 'et11:membership:686', 'et11:membership:691')),
 'd7b32a1c686d9b7d881a49e25646c7835ca65864fa7cceaa73194110ad350d1a': frozenset(('et11:membership:1814', 'et11:membership:1815', 'et11:membership:1821', 'et11:membership:1827', 'et11:membership:1829', 'et11:membership:1841', 'et11:membership:1935', 'et11:membership:1937', 'et11:membership:1938', 'et11:membership:1939', 'et11:membership:1944', 'et11:membership:1945', 'et11:membership:1946', 'et11:membership:783', 'et11:membership:784', 'et11:membership:785', 'et11:membership:786', 'et11:membership:798')),
 '18f8b4542a9a389e01c2b8482d1ded587a81d547bc78b926282e8a8ece01a60e': frozenset(('et11:membership:12700', 'et11:membership:12705', 'et11:membership:12707', 'et11:membership:4511', 'et11:membership:4515', 'et11:membership:5301', 'et11:membership:5302', 'et11:membership:5606', 'et11:membership:5608', 'et11:membership:5609', 'et11:membership:5610', 'et11:membership:5611', 'et11:membership:5615', 'et11:membership:5616', 'et11:membership:5617', 'et11:membership:5618', 'et11:membership:5619', 'et11:membership:5622')),
 '37c8a22fb477405102e55ee40098a09a25f02956f41398866188fb133ead7cfe': frozenset(('et11:membership:1019', 'et11:membership:10629', 'et11:membership:1170', 'et11:membership:2455', 'et11:membership:4211', 'et11:membership:4337', 'et11:membership:5189')),
 '3b49ce0948d56e0c966bfe27cc78c726e6b1b1aa19b868cd0f4c39b524ff5d61': frozenset(('et11:membership:10390', 'et11:membership:11760', 'et11:membership:12472', 'et11:membership:2866', 'et11:membership:3143', 'et11:membership:3676', 'et11:membership:3683', 'et11:membership:3934', 'et11:membership:4209', 'et11:membership:5245', 'et11:membership:6003', 'et11:membership:6015', 'et11:membership:6712')),
 '52baf1cc8c6f996e98ada1817e94cc9cbc61e7e13614e46d872e54ad62e4e349': frozenset(('et11:membership:3458', 'et11:membership:805', 'et11:membership:809', 'et11:membership:8633')),
 '5b6886605084a3568cdc81b0bcba6158663ac5610fd6d666bf6021efcf08b398': frozenset(('et11:membership:10446', 'et11:membership:10447', 'et11:membership:2775', 'et11:membership:2776', 'et11:membership:3574', 'et11:membership:3578', 'et11:membership:4384', 'et11:membership:4998', 'et11:membership:8342', 'et11:membership:8343', 'et11:membership:91', 'et11:membership:92', 'et11:membership:9984', 'et11:membership:9985')),
 'a075bc11c436361de3be705522d9ec1719a7a6cabdcd3d9be6da2a51daadea37': frozenset(('et11:membership:10230', 'et11:membership:10231', 'et11:membership:3881', 'et11:membership:9269', 'et11:membership:9270', 'et11:membership:9272', 'et11:membership:9279', 'et11:membership:9972')),
 'f51bc948475555cd610ffc54c798679b878d3842ac37f976e6e6165945402d21': frozenset(('et11:membership:10016', 'et11:membership:10697', 'et11:membership:1653', 'et11:membership:1657', 'et11:membership:1663', 'et11:membership:1951', 'et11:membership:1952', 'et11:membership:1953')),
 'ffdef7e8973c1129c564db514e83db33c69306c66f52e82715663d7173ffa8ff': frozenset(('et11:membership:10571', 'et11:membership:10573', 'et11:membership:10574', 'et11:membership:10578', 'et11:membership:10579', 'et11:membership:12328', 'et11:membership:1300', 'et11:membership:1302', 'et11:membership:1304', 'et11:membership:1306', 'et11:membership:1346', 'et11:membership:1347', 'et11:membership:1348', 'et11:membership:2504', 'et11:membership:2505', 'et11:membership:2512', 'et11:membership:4244', 'et11:membership:4245', 'et11:membership:4252', 'et11:membership:4450', 'et11:membership:5280', 'et11:membership:5281', 'et11:membership:5285', 'et11:membership:6169', 'et11:membership:6170', 'et11:membership:6171', 'et11:membership:6176', 'et11:membership:6177', 'et11:membership:8613', 'et11:membership:8614', 'et11:membership:8617', 'et11:membership:8618', 'et11:membership:9285', 'et11:membership:9294')),
 '1f21e9d999b68a8f09eb59c02a3efe21a6f6f08769f0825189ac902e2e7e8a24': frozenset(('et11:membership:896', 'et11:membership:900', 'et11:membership:9757')),
 '6be8f88614adcc17be176ea5d84c61fcc21f8218d196ee8cbf3c04a510577e96': frozenset(('et11:membership:10958', 'et11:membership:3248', 'et11:membership:3250', 'et11:membership:328', 'et11:membership:329', 'et11:membership:4485', 'et11:membership:4486')),
 '7d8fe7d0e02eac41b016a2d8deb9fb90e05fddf68a11f97292dfb24904e6aa0d': frozenset(('et11:membership:10037', 'et11:membership:2492', 'et11:membership:2495', 'et11:membership:2741', 'et11:membership:2745', 'et11:membership:293', 'et11:membership:3690', 'et11:membership:3695', 'et11:membership:3697', 'et11:membership:3783', 'et11:membership:4125', 'et11:membership:4231', 'et11:membership:4363', 'et11:membership:4364', 'et11:membership:4365', 'et11:membership:4368', 'et11:membership:4434', 'et11:membership:4437', 'et11:membership:4442', 'et11:membership:4968', 'et11:membership:4969', 'et11:membership:6026', 'et11:membership:8325', 'et11:membership:8605')),
 'ccc6f5a2126c01b933818b47e4cdf22e8e7b74a594d7e86cee42cc27c8b73b5c': frozenset(('et11:membership:10857', 'et11:membership:10864', 'et11:membership:12716', 'et11:membership:12726', 'et11:membership:166', 'et11:membership:173', 'et11:membership:2570', 'et11:membership:2758', 'et11:membership:2759', 'et11:membership:2771', 'et11:membership:2772', 'et11:membership:3997', 'et11:membership:4000', 'et11:membership:424', 'et11:membership:425', 'et11:membership:432', 'et11:membership:4374', 'et11:membership:4379', 'et11:membership:442', 'et11:membership:4451', 'et11:membership:4458', 'et11:membership:4977', 'et11:membership:4985', 'et11:membership:7665', 'et11:membership:7667', 'et11:membership:9982', 'et11:membership:9983')),
 'f2ff029125fdc240d52fd96c30f43c3672c0b8a61380cd560d2fae0a0aca8cfc': frozenset(('et11:membership:1002', 'et11:membership:10058', 'et11:membership:1026', 'et11:membership:12238', 'et11:membership:2855', 'et11:membership:2859', 'et11:membership:3649', 'et11:membership:3652', 'et11:membership:5244', 'et11:membership:5250', 'et11:membership:5822', 'et11:membership:6951', 'et11:membership:731', 'et11:membership:748', 'et11:membership:8062', 'et11:membership:996')),
 "39addbd11a8774a3392ee08009005fd76a453cb90dbd54dd10557f745d9b419e":
 frozenset(f"et11:membership:{n}" for n in (4298,4221,4228,902,914)),
 "d0e4f284f6cea6bc5c35d3218964a981c28a39d4286647c679d408d907d030cc":
 frozenset(f"et11:membership:{n}" for n in (9190,9191,9286,9295,9289,9290,10675,10676,10688,10689,518,527,2762,2763,2752,2753,2756,2757,10429,10430)),
 "fc8263fc480109b60d0a1e180cc095b0556503496a92ce07274abfc7034c587b":
 frozenset(f"et11:membership:{n}" for n in (10085,10088,10089,10090,10422,10423,12174,12704,12709,12710,1745,1746,2556,2557,2558,3282,4233,4510,4516,4517,7713,7944,7951,7958,8601,8602,8606,8831,9663,9664,9668)),
 "897cf916109b7c5895b95220d0f36dccffa529fb69e647fb2175d1c5e1827912":
 frozenset(f"et11:membership:{n}" for n in (1165,1111,1112,1166,1169,2545,2549,12419,12487,484,4292)),
 "08d64cdd3fd901f2fb72f093a3ce351870bcb9621392077a94d6835d1279b890":
 frozenset(f"et11:membership:{n}" for n in (10855,171,3293,11473,6981,12849,3565,10427,1754,3373,12447,9192,303,12519,12595,12588,8851,3794,1623,12020)),
 "565c9a1dc728cc3fce7a35abc77d7ce4a764c836c91c9f41d72d013d23952d77":
 frozenset(f"et11:membership:{n}" for n in (1658,1659,5854,5856,5664,5665,3076)),
 "9f0533cf950f5784a6f6182c460c902855ab0a86d0720d0275aab08988ad6ca5":
 frozenset(f"et11:membership:{n}" for n in (3753,8539,722)),
 "53dd360a9e7c99ff8aa5827860c5ea0761e14caaf9fc118b5404fce98c3b6e0c":
 frozenset(f"et11:membership:{n}" for n in (12421,12422,12426,12427,4490,4497,4498,5194,5197,3263)),
 "14c59b011219047ab4ffafc0df086d60435943d7481e287f4f00bb3c169e1e02":
 frozenset(f"et11:membership:{n}" for n in (10064,10065,3085,3086,12674,12680,10530,10538)),
 "88783e6233581e619efe8ba2f3a8dfcd26713fb61cfd33bd1e472880486bda9e":
 frozenset(f"et11:membership:{n}" for n in (3252,7070,909,738,750,8303,11748,12565,2550,2551,2552,7464,7466,7710,7711,1028)),
 "26d9e27c4217cc8666a5408bb0d41a4c27d691543541c58626259c0d3ba54c74":
 frozenset(f"et11:membership:{n}" for n in (12517,10666,2555,8560,8561,8562,8564,4367,11724)),
 "e5b401ec194a0ada65d52fe0c751bd70cc900bd3856d3d68e5cc5b43ab54a0c0":
 frozenset(f"et11:membership:{n}" for n in (1817,2882,426,10431,4523,10569)),
 "9414999c0cf0fa1814e08e5cf4581191575910ee6e3190c9b5774ad73b3c49c2":
 frozenset(f"et11:membership:{n}" for n in (3962,779,943,4134,4141,3169,10156,5267,5274,5220,12787,5839,12182,4251,4309,11015,11030,11830,11812,6059,1836)),
 "8f78f43392aa837607ee1a28c200b75ca6caf2e281e4ea8172ee3d0ab546fdb2":
 frozenset(f"et11:membership:{n}" for n in (8631,8632,11037,11040,11042,11047,7115,7116,7117,7118,12217,12229,12338,12339)),
 "fed4973f53864b0e2a5083d2bd79fffa7fe4bd82c013cf83cf8914fdc6751fbb":
 frozenset(f"et11:membership:{n}" for n in (10416,10660,11723,12512,2560,3354,4361,8563)),
 "4f9cde80c6c8b931ed93d91dd723e1c0dfdf8b4591b4afc94a7b42d8a7d95e79":
 frozenset(f"et11:membership:{n}" for n in (8537,8538,8543,8544,9222,11039,8577,8578)),
 "e31e662d91f519147e863822c85bfa053e95eb006ea97798ab86b820e3d2b9e8":
 frozenset(f"et11:membership:{n}" for n in (1782,817,3931,363,12764,10124,10532)),
 "a8206e2f377e44c6eaa68969c6031793d510faa969ae48192a471e5dbbbd5d9a":
 frozenset(f"et11:membership:{n}" for n in (514,8327,10081)),
 "91de70a460669cdac12a1ba6d7398b67d705ab57dae55e8e2b423994a88761a8":
 frozenset(f"et11:membership:{n}" for n in (6972,423,11804,10200,4520,12271,12653,4324,1825,1826,8517,428,429,158,7985,11818,12735)),
 "188ba346d887dde4be15287d7c5ac7a3fc48ba7fdb6ee1689d3766514e74dd38":
 frozenset(f"et11:membership:{n}" for n in (10982,10986,10652,10408,10905,10906,10907,10911,5202,5203,10984,10648)),
 "2513ee9395f5e1ecbaf06cf65fca590d3d6ed7cc2f4ebc0e3d16cbd226b5cf1b":
 frozenset(f"et11:membership:{n}" for n in (400,3947,3950,4964,5209,6962,7651,9173,9968,9969,10140,10141,10658,12172,12181)),
 "2aca2b15ed544c9909d626b83b53002e4d199bfa4aed671555fb270fa872f8e2":
 frozenset(f"et11:membership:{n}" for n in (12040,12041,11352,11353,11357,11364,12554,12553,10885,10886,9324,3322)),
 "5b80a9ade329a68d9e2b46dfceb431ac4ec2ac86dbd74d95172eea171d21e392":
 frozenset(f"et11:membership:{n}" for n in (361,362,9941,9942,9649,9653,9654,12669,12670,2730,2731,10635,10637,1546,1547,9240,9249)),
 "b7d32a1ebd5690ad075fe729c5a668cb6f98d2c4e560781fdda771d55c05beb8":
 frozenset(f"et11:membership:{n}" for n in (2536,2538,5014,5007,12039,12047)),
 "c48839f94c4aa96696ae14aa2c20ce94e41b457a1555a2c861bb1fe91df5e343":
 frozenset(f"et11:membership:{n}" for n in (146,153,382,384,687,778,5341,5342,5401,6034,7720,11454)),
 "7850bc3de8762d7b5483b3c626322fa05b86d88ab658ecdc95b4d0bf958d0a41":
 frozenset(f"et11:membership:{n}" for n in (4479,4481,4487,9316,9322,9319,2533,11837,11839,8875,8877,9233)),
 "6e984d6dea4f8328aaa6ee9556d6887f34c7e2b7544d23fcf63779f975450c6c":
 frozenset(f"et11:membership:{n}" for n in (1071,983,10051,12719,12023,4449,10674,4315,528,10097,5624,3301,8518,978)),
 "1bc6edcdfcd18e787ce90ab0038b321b82a7a5aa6073c3b981c1f4221d8e25c8":
 frozenset(f"et11:membership:{n}" for n in (2474,2472,2475,4957)),
 "34f7284a864edc060c8b614ae8b2bc9cf2a72fdb8c5f6e86f292ba1fd731d689":
 frozenset(f"et11:membership:{n}" for n in (1652,4480,5806,9314,9315,9321,9317,9323,11359,11360,11495)),
 "d52d32a2ffefb20cc6f02915826487cd8b61af1886e2739e22b68d8d4ad5dfd0":
 frozenset(f"et11:membership:{n}" for n in (7738,1365,9304,4392,12538,8086,12724,10437,3717,10093,10098,9577)),
 "b5a4a171402c32d7771472b1bf3582935e12bd5314e4d81f0f8135bcb9c3e6f9":
 frozenset(f"et11:membership:{n}" for n in (11761,10181,475,10821,10768,8817)),
 "113d8eff0db82c55c7e9ca1fbe85c2e7fe3d0b8871a16b2cacd5f2501ce07cc9":
 frozenset(f"et11:membership:{n}" for n in (11781,5837,3217,8368)),
 "33b44683c9095701881db991c2400a2d587d7af43f0c5d8c5a6f0d139f032272":
 frozenset(f"et11:membership:{n}" for n in (2736,10776,6726)),
 "1e47a9f32e44055c3097c64485d77f6da7159f06190e9a790eb6969fdb7d6bec":
 frozenset(f"et11:membership:{n}" for n in (12293,12558)),
 "63d6378e09ef2d4070053dde51c2e1d316ed5b0dbdb45a4509359fdb19be70c6":
 frozenset(f"et11:membership:{n}" for n in (399,4967,8326,9662,10415,11001,11006,11309,11458,12627)),
 "1e6a47ce93eccab5a3d3b957416d6925cec7b1ff87d4a7d2de51689235ac1330":
 frozenset(f"et11:membership:{n}" for n in (10451,12294,12555)),
 "5ede3a7205e6cfbd8a8ae0f4d52b6d7d9ffb26ab4d3ac91d347291031b169cc1":
 frozenset(f"et11:membership:{n}" for n in (4942,1132,5581,259,4111)),
 "2bb73c126bbd4b5dbb938aced53c339d5a0a72cc8e2d94b8e3de958b9a4fe665":
 frozenset(f"et11:membership:{n}" for n in (12642,8844,3370,936,12456,4452,10202,10201)),
 "2b12187be0e2b34dee56003011ba8d622504e102e4d55fb3686b4d3e9d1b6415":
 frozenset(f"et11:membership:{n}" for n in (1005,1007,2699,3873,12677,4343,3872,9560)),
 "d5c38bbdbe6ae4165abb1a4f943d6612e9a7bfe1946f9117f5cedd3c49409b6f":
 frozenset(f"et11:membership:{n}" for n in (3362,1721,1368,6742,9992,1308,12530,8322)),
 "cea048d546535de31fc656d29d182445ef7405b4aa70837a3bffaa2946d5e201":
 frozenset(f"et11:membership:{n}" for n in (4380,5688,12647)),
 "5667f97aba7d2d57ebab947c386b7bc803336b98f07eff9ee41168838c5b428b":
 frozenset(f"et11:membership:{n}" for n in (5716,5769,3937,5307,4448,11227)),
 "de993d184cca006a24d01e62fe5af520e7e173492dbb26f1bb79ffec8a763be2":
 frozenset(f"et11:membership:{n}" for n in (12299,1091,856,7483,12845,10449)),
}
EXCLUSIONS=(
 "owner-exact-model-decisions-20261203-exclusions.jsonl.gz",
 "owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz",
)

def load_model_batches(paths, db, archived, reviewed, groups, work):
    if not paths:return {}
    if db is None:raise ValueError("reviewed packets require locked development archive")
    import gzip
    excluded=set()
    for name in EXCLUSIONS:
        with gzip.open(work/name,"rt",encoding="utf-8") as h:
            excluded.update((q["language"],q["word"].casefold()) for q in map(json.loads,h))
    pending={i:g["old_model"] for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
    out={}
    for path in paths:
        raw=Path(path).read_bytes(); lock=APPROVED.get(sha256(raw).hexdigest())
        if lock is None:raise ValueError("reviewed model packet not checksum-approved")
        p=json.loads(raw)
        if any(p[k] for k in ("production_changed","membership_changed","frequency_changed",
                               "global_representative_certified","applied_to_experimental_registry")):
            raise ValueError("only development model evidence is allowed")
        seen=set()
        for q in p["records"]:
            i=q["scope"]; old=q["old_model"];la=q["language"];word=q["word"]
            if (i not in lock or i in out or i in reviewed or pending.get(i)!=old or not q["development_only"]
                or q["authority"]!="exact_confirmed_archive_scope" or q["frequency_F"] is not None
                or (la,word.casefold()) in excluded):
                raise ValueError("reviewed model scope already decided, protected or outside approved packet")
            r=db.execute("select role,status,model_id from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not r or r!= (q["role"],"derivative_working_only",old) or r[0]=="base" or r[1]!=q["base_status"]:
                raise ValueError("reviewed model scope not eligible")
            key=q["documented_model"];component=q["documented_first_component"]
            if not key.startswith("stage643:model:"+q["family"].split(":")[-1]+":"+la+":") or not component:
                raise ValueError("reviewed model key drift")
            bind=dict(q,evidence_lane="reviewed_checksum_approved_development_formation")
            bind["spelling_upper_F"]=cap_from_base(archived(db,bind,old))
            out[i]=bind;seen.add(i)
        if seen!=lock or len(seen)!=p["bindings"]:raise ValueError("reviewed model packet scope loss")
    return out
