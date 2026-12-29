"""Our own level pictures, drawn from simple shapes on a 22-cell wide grid (x 0..22, y 0..25).
  python draw_own.py <out dir>      writes <name>.png for every picture and own_eyes.json
One line per picture:  Title | group | shapes | eyes (x y size)
  e cx cy rx ry C   ellipse        r x y w h C [radius]   box        p x,y x,y .. C   polygon
  l w x,y x,y .. C  thick line     a cx cy r from to w C  arc        a leading m also draws the mirror image
Colour x cuts a hole."""
import json, math, os, sys
from PIL import Image, ImageDraw
C = dict(R="#ef4444", O="#fb8b24", Y="#facc15", G="#22b455", D="#15703a", B="#3b82f6", N="#27408b", S="#7dd3fc", P="#8b5cf6", K="#f472b6",
         W="#f4f6ff", L="#9ca3af", H="#525c6b", J="#8a4b1f", T="#dda15e", C="#fde2b3", M="#9f1239", V="#14b8a6", I="#a3e635", X="#1b1b28")
PICS = """
Windmill|Places|p 7,8 15,8 18,25 4,25 C;p 6,9 11,3 16,9 R;r 9,19 4 6 J;l 2.4 2,1 20,17 B;l 2.4 20,1 2,17 B;e 11 9 2 2 Y|
Sandcastle|Places|r 2 13 18 12 T;r 0 8 6 17 T;r 16 8 6 17 T;r 8 6 6 10 T;p -.5,8 3,3 6.5,8 R;p 15.5,8 19,3 22.5,8 R;p 7.5,6 11,0 14.5,6 R;r 8.5 18 5 7 J 2;r 2 11 2 3 J;r 18 11 2 3 J|
Water Well|Places|r 3 15 16 10 L 1;r 2 13.5 18 3 H;r 4 5 2 10 J;r 16 5 2 10 J;p 0,7 11,0 22,7 R;r 9.5 7 3 3 J;r 9 9.5 4 4 B|
Submarine|Travel|e 10.5 15 10.5 6.5 Y;r 7 4 7 7 Y 1;l 2 11,5 11,0 15,0 R;r 18 10 4 10 R 1;e 5 14 2.2 2.2 S;e 10.5 14 2.2 2.2 S;e 16 14 2.2 2.2 S|
Hot Air Balloon|Travel|e 11 8.5 11 8.5 R;e 11 8.5 6.4 8.5 Y;e 11 8.5 2.4 8.5 R;p 3,13 19,13 14,19 8,19 R;p 7,14 15,14 13,19 9,19 Y;r 7.5 20 7 5 J 1;r 8 18.5 2 2 J;r 12 18.5 2 2 J|
Igloo|Places|e 11 16 11 12 S;r -1 16 24 14 x;r 0 15 22 5 S;l 1.6 1,11 21,11 W;l 1.6 0,16 22,16 W;l 1.6 7,4 7,11 W;l 1.6 15,4 15,11 W;r 6 12 10 8 W 4;r 8 14 6 6 N 3|
Red Barn|Places|p 0,10 4,3 11,0 18,3 22,10 W;p 2,10 5.5,4.5 11,2 16.5,4.5 20,10 R;r 1.5 10 19 14 R;r 6 14 10 10 W;l 1.8 7,15 15,23 R;l 1.8 15,15 7,23 R;r 9 5 4 4 W|
Scarecrow|People|r 10 12 2.5 13 J;r 0 12 22 4 R;r 6 12 10 8 R;p 5,20 17,20 18,23 4,23 B;e 11 7.5 5 5 C;p 5.5,4.5 11,-2 16.5,4.5 J;r 2 3.5 18 2.4 J;r 0 12 2.5 4 Y;r 19.5 12 2.5 4 Y|9 7.4 1.3;13 7.4 1.3
Birdhouse|Places|p 0,10 11,0 22,10 20,12 2,12 R;p 3.5,10 11,3.5 18.5,10 18.5,20 3.5,20 Y;e 11 11.5 3 3 J;r 9.8 15.5 2.4 3 R;r 9.5 20 3 5 J|
Bee Hive|Nature|e 11 4 5 4 Y;e 11 8 8 4 O;e 11 12 10 4 Y;e 11 16 11 4 O;e 11 20 9 4 Y;e 11 16 3 3 J|
Pirate Ship|Travel|p 0,15 22,15 18,24 4,24 J;r 10 1 2 15 T;p 12,2 21,8 12,13 W;p 10,3 2,8 10,13 W;p 11,0 17,0 17,3 11,3 X;r 0 14.5 22 2.4 Y;e 7 19.5 1.4 1.4 Y;e 12 19.5 1.4 1.4 Y;e 17 19.5 1.4 1.4 Y|
Digger|Travel|r 1 11 10 7 Y 1;r 2 5 7 7 S 1;l 2.4 10,12 15,4 19,9 Y;p 16,9 22,9 21,15 16,14 H;r 0 18 14 5 H 2;e 3 20.5 1.4 1.4 L;e 7 20.5 1.4 1.4 L;e 11 20.5 1.4 1.4 L|
Cement Mixer|Travel|r 0 7 6 10 O 1;r 1 8.5 3.6 4 S;p 7,14 9,4 19,1 22,8 19,14 L;p 11,14 13,3 16,2 17,14 O;r 0 15 22 3 H;e 4.5 19 3 3 X;e 12 19 3 3 X;e 18.5 19 3 3 X|
Watering Can|Objects|r 5 9 12 13 G 1;r 4 8 14 2.5 D;l 2.4 5,18 1,11 0,8 G;l 2.6 -1,8 3,6 D;a 16 14 5 -80 80 2 D;e 11 8 5 2 D|
Wheelbarrow|Objects|p 0,6 17,6 14,15 4,15 G;l 2 13,13 22,8 J;l 2 12,14 15,21 H;e 4 18 3.8 3.8 H;e 4 18 1.6 1.6 L;e 8 5 5 3.4 J|
Electric Iron|Objects|p 0,19 4,10 12,8 20,8 22,19 B;r 0 18 22 3 L;a 13 9 6 180 330 2.4 N;r 15 5.5 5 2.4 N;e 9 14 2 2 Y|
Toaster|Objects|r 3 3 7 9 T 2;r 12 3 7 9 T 2;r 4.5 4.5 4 7 C;r 13.5 4.5 4 7 C;r 0 9 22 12 R 3;r 17 12 2.5 5 W;r 2 20 4 2.5 H;r 16 20 4 2.5 H|
Washing Machine|Objects|r 1 0 20 24 W 2;r 1 0 20 5 B 1;r 3 1.5 5 2 W;e 16 2.5 1.4 1.4 Y;e 11 14.5 7.4 7.4 L;e 11 14.5 5.4 5.4 S;p 6,15 9,13.5 12,15.5 16,14 16,17 11,20 6.5,17.5 B|
Fridge|Objects|r 3 0 16 25 V 2;r 3 8.5 16 1.6 W;r 5 3 2 4 W;r 5 12 2 6 W;r 12 12 4 4 Y;r 12 2.5 4 3 R|
Frying Pan|Objects|e 8.5 13 8.5 8.5 H;l 3 15,8 22,1 R;e 8.5 13 6 5.4 W;e 8.5 13 2.9 2.9 Y|
Cooking Pot|Objects|r 2 9 18 13 R 3;r 0 11 22 3 M;r 1 6.5 20 3 L;e 11 6.5 8 3 L;e 11 2.8 2 1.8 X;r 5 14 2 5 K|
Table Lamp|Objects|p 6,0 16,0 21,11 1,11 Y;r 1 9.5 20 2 O;r 10 11 2.4 10 J;e 11 17 3.4 4 B;r 5 21.5 12 3 J 1|
Table Fan|Objects|e 11 9 9.6 9.6 B;e 11 9 7.6 7.6 W;e 11 5 2.6 3.6 S;e 7.6 11.5 3.6 2.6 S;e 14.4 11.5 3.6 2.6 S;e 11 9 2 2 R;r 9.8 18 2.6 4 B;r 5 21.5 12 3 B 1|
Rocking Horse|Objects|e 11 12 6.5 4 T;p 13,11 16,2 20,3 22,7 19,8 17,13 T;l 2.6 14,3 12,10 R;l 2.6 7,14 6,20 T;l 2.6 15,14 16,20 T;e 10 9 3 2 R;a 11 6 17 48 132 2.2 B;l 2.4 5,11 2,15 R|18.3 5 1.2
Baby Pram|Objects|e 11 11 10 9 K;r 0 1 11 9.6 x;e 11 11 10 9 K;p 11,11 11,1 -1,1 -1,11 x;r 1 10 20 3 P;r 1 11 20 4 K;e 11 14 10 4.6 K;l 2 1,11 -1,6 H;e 6 21 2.8 2.8 H;e 16 21 2.8 2.8 H;r 1 10 20 2 P|
Pinwheel|Objects|r 10 10 2.2 15 J;p 11,9 11,0 20,0 R;p 11,9 20,9 20,18 Y;p 11,9 11,18 2,18 G;p 11,9 2,9 2,0 B;e 11 9 1.8 1.8 W|
Spinning Top|Objects|r 9.8 0 2.6 6 J;e 11 10 11 5.4 R;p 0,11 22,11 12,24 10,24 B;r 0 10 22 3 Y;p 5,17 17,17 15,20 7,20 Y|
Toy Blocks|Objects|r 6 1 10 10 R 1;r 0 12 10.5 10.5 B 1;r 11.5 12 10.5 10.5 G 1;p 11,3 14,9 8,9 W;e 5.2 17.2 2.8 2.8 W;r 14.2 14.8 5 5 W|
Tabla|Objects|p 0,8 10,8 9.4,22 .6,22 T;p 12,11 22,11 21,22 13,22 L;e 5 8 5 3 W;e 17 11 5 2.8 W;e 5 8 2.2 1.4 X;e 17 11 2.2 1.4 X;r 0 21 10 3 R 1;r 12 21 10 3 R 1|
Sitar|Objects|e 8 19 7.6 6 O;e 8 18 3 2.4 J;l 3 10,15 18,1 J;e 18.6 2 2.6 2.4 O;l 2 15,2 20,6 Y|
Dhol|Objects|e 11 12 10.6 7.6 R;r 0 5 4 14 Y 2;r 18 5 4 14 Y 2;l 1.8 4,7 9,17 14,7 18,17 Y;l 2 3,4 11,0 19,4 J|
Samosa|Food|p 11,1 22,19 0,19 T;p 11,1 14,6 4,19 0,19 O;e 5 21 4.6 2.4 G;e 13 21 4.6 2.4 G;e 18 20.6 3 2 R|
Jalebi|Food|e 11 11 11 11 O;e 11 11 8.6 8.6 x;e 11 11 7 7 O;e 11 11 4.6 4.6 x;e 11 11 3 3 O;r 9.6 1 2.8 20 O;l 1.6 3,5 7,2 Y;l 1.6 15,20 19,17 Y|
Idli|Food|e 11 17 11 5.4 V;e 6 11 5.6 4 W;e 16 11 5.6 4 W;e 11 15 5.8 4 W;e 5 17.4 2.8 1.8 O;e 17.4 17.4 2.6 1.8 G|
Papaya|Food|e 11 12.5 9.4 12 G;e 11 12.8 7.6 10.4 O;e 11 14 3.8 6.4 Y;l 2 11,0 11,2 J|11 10 1.4;10.3 13.4 1.4;11.8 16.6 1.4
Dragon Fruit|Food|e 11 13 10 11 K;p 11,4 7,-1 12,1 G;mp 2,9 -1,4 6,5 G;mp 1,17 -1,12 4,13 G;p 11,3 15,-1 14,5 G;e 11 14 7 8 W|9 11 1.2;13 11.6 1.2;10.4 15 1.2;13.4 17 1.2;8.4 18 1.2
Pomegranate|Food|e 11 13.5 11 10.5 R;p 7,4 6,-1 9,2 11,-1 13,2 16,-1 15,4 M;p 11,6 19,9 18,18 11,21 C;e 14 10.6 1.8 1.8 M;e 16 14.4 1.8 1.8 M;e 13 15.6 1.8 1.8 M|
Guava|Food|e 11 12.5 10.6 11.4 G;e 11 13 8.4 9 C;e 11 13 5.4 6 K;p 11,2 17,-1 18,3 D|9.6 11 1.1;12.6 11.6 1.1;11 15 1.1
Radish|Food|e 11 14 8 7.6 K;p 5,17 17,17 11.6,25 10.4,25 W;e 6 4 3.4 5 G;e 16 4 3.4 5 G;e 11 3.4 3.2 5 D|
Cauliflower|Food|e 6 8 5.4 5.4 C;e 16 8 5.4 5.4 C;e 11 5.6 6 5.6 C;e 11 11 7 5 C;p 0,9 5,12 11,16 17,12 22,9 20,20 14,23 8,23 2,20 G;p 9,14 13,14 13,24 9,24 I|
Corn Dog|Food|r 8 0 7 18 O 3.4;l 2 9,3 14,6 9,9 14,12 9,15 Y;r 10.4 17 2.4 8 T|
Popsicle|Food|r 4 0 14 18 K 6;r 4 7 14 5 Y;r 4 12 14 6.6 S 1;r 9.6 18 3 7 T 1|
Macaron|Food|e 11 6.6 10.6 6 K;r 1 9 20 3.6 W;e 11 16 10.6 5.4 K;r .4 12 21.2 4 K;r 1.4 9.4 19.2 3 W|
Gingerbread Man|Food|e 11 5 5 5 T;r 1 9.6 20 5 T 2.4;r 6.5 9 9 10 T 2;l 5 8.4,18 5.4,23 T;l 5 13.6,18 16.6,23 T;r 1.6 10.4 2 3.4 W;r 18.4 10.4 2 3.4 W;r 9.8 11 2.4 6 R|9 4.4 1.2;13 4.4 1.2
Candy Cane|Food|a 9 7 6 180 360 4.6 R;l 4.6 15,7 15,24 R;l 4.6 3,7 3,9 R;l 2.4 12.6,14 17.4,11 W;l 2.4 12.6,20.4 17.4,17.4 W;l 2.4 6,0 8,5.4 W;l 2.4 12.6,6 17,3 W|
Pudding|Food|p 5,6 17,6 21,19 1,19 Y;e 11 6 6 3 J;p 5,6 17,6 18,11 15,9 12.6,12 9,9 6,12 4,10 J;e 11 20 11 3 S;e 11 2 2.4 2.2 R|
Milkshake|Food|p 4,9 18,9 15.4,25 6.6,25 K;e 11 7.4 7.6 4.6 W;e 8 4.6 4 3 W;l 2 14,8 18,-1 B;e 10 1.6 2.4 2.2 R;r 5.4 14 11.4 3 W|
Soda Can|Food|r 4 2 14 21 R 2;r 5 0 12 3 L 1;r 5 22 12 3 L 1;p 4,9 18,7 18,14 4,17 W|
Ketchup|Food|r 5 8 12 17 R 3;p 7,9 15,9 13,3 9,3 R;r 9.4 0 3.4 4 W;r 6.6 13 9 7 W 1;e 11 16.4 2.4 2.4 G|
Honey Dipper|Food|l 2.4 1,1 11,12 J;e 14 15.4 7.4 7.4 T;l 1.7 9,18 17,9 J;l 1.7 12,21 20,12 J;e 19 22.4 2.4 2.6 O|
Walrus|Nature|e 11 10 10.6 10 J;e 7.4 14 5 4 T;e 14.6 14 5 4 T;p 6,17 9.4,17 8,25 W;p 12.6,17 16,17 14,25 W;e 11 11.6 2 1.4 X|7 7 1.7;15 7 1.7
Sea Horse|Nature|e 12 5 5 4.6 O;r 2 4.4 7 3 O 1;e 12 12.6 5 6 O;a 9 19 4 -90 180 3.2 O;p 16,8 22,11 16,15 Y;p 9,1 12,-2 15,1 Y;e 10.4 13 2.4 4 Y|11.6 4.8 1.5
Starfish|Nature|p 11,0 14.4,7.6 22,8.4 16.4,14 18,22.6 11,18 4,22.6 5.6,14 0,8.4 7.6,7.6 O;e 11 12.4 5.4 5 O;l 1.7 11,3 11,10 Y;l 1.7 3,10 9,12 Y;l 1.7 19,10 13,12 Y|9 12 1.4;13 12 1.4
Stingray|Nature|p 11,1 22,11 13,18 9,18 0,11 N;e 11 10 7 7.4 B;l 2 11,17 12,21 9,25 N;e 11 13 3 2.4 S|8.6 6.6 1.5;13.4 6.6 1.5
Toucan|Nature|e 8 13 7 9 X;e 9 7 6.4 6 X;p 13,2 20,3 22,8 20,11 19,8 13,9 O;p 13,7 19,7.4 20,10 13,9.4 R;e 10.4 11 4 4 W;p 4,20 9,20 6,25 2,25 X;r 7 21 9 2.4 J|10 5.4 1.6
Ostrich|Nature|e 12 13 8.6 5.6 X;l 2.6 5,11 5,3 K;e 5.4 3 3.4 2.8 K;r 0 3 3.4 2 O;l 2.2 10,18 9,25 K;l 2.2 15,18 16,25 K;e 19.4 11 2.6 3.4 W;e 12 11 4.4 2.4 H|5.4 2.8 1.3
Porcupine|Nature|p 22,17 21,9 18,10 17,4 14,7 11,2 9,6 5,4 6,9 3,10 6,13 5,18 J;e 12 14 7 5.4 J;e 5 16 5 3.6 T;e .8 16 1.2 1.2 X;r 6 19 3 3 T;r 15 18.4 3 3.6 T;e 14 13 4 3 T|4.6 14.8 1.3
Axolotl|Nature|e 11 12 9 7.6 K;ml 2.2 3,8 -1,4 M;ml 2.2 2,12 -1,11 M;ml 2.2 3,15 -1,18 M;l 1.6 8,15.4 11,16.6 14,15.4 M;e 11 20 5 4 K|6.6 11 1.8;15.4 11 1.8
Narwhal|Nature|e 11 15.6 10 6.6 B;p 1,16 22,16 17,22.6 5,22.6 S;p 3,10 6,10 1,0 Y;p 18,13 22,5 23,12 B;e 21 7 2.2 3 B|5.6 14 1.6
Chameleon|Nature|e 11 11 8 5 G;e 4.6 9.6 4.6 4 G;p 3,6 8,2 9,8 G;a 18 14 3.4 -110 200 2.6 D;l 2.4 8,14 7,19 G;l 2.4 14,14 14,19 G;r 0 19 22 2.6 J;l 1.8 9,7 9,14 Y;l 1.8 13,7 13,14 Y|4 8.6 2
Red Panda|Nature|e 11 13 10.6 9.6 O;mp 1,9 0,0 8,4 W;mp 2,8 1.6,2.4 6.4,5 J;e 6 15 4 4.6 W;e 16 15 4 4.6 W;e 11 17 5 4.6 W;e 11 15 1.8 1.4 X|6.6 11.4 1.8;15.4 11.4 1.8
Reindeer|Nature|e 11 15 6.6 9 J;ml 2.2 6,7 2,0 T;ml 2.2 4,4 -1,4 T;mp 5,10 0,8 1,13 J;e 11 20 4.6 4.4 T;e 11 18.4 2.4 2 R|8.4 12.6 1.6;13.6 12.6 1.6
Zebra Face|Nature|r 5 4 12 19 W 5;mp 6,5 3,0 9,2 W;p 9,0 13,0 13,8 9,8 X;l 2 5,9 9,10 X;l 2 17,9 13,10 X;l 2 5,14 8,14.6 X;l 2 17,14 14,14.6 X;r 6 18 10 7 H 3|7.6 11.8 1.5;14.4 11.8 1.5
Giraffe Face|Nature|r 5.5 6 11 13 Y 4;ml 2.2 8,7 7,1 J;mp 6,8 0,6 2,11 5.4,11 Y;r 4.6 16 12.8 9 T 4;e 11 8 2.6 2 J;e 7.4 14.6 1.6 1.4 J;e 14.6 14.6 1.6 1.4 J|8 11.4 1.6;14 11.4 1.6
Elephant Face|Nature|e 4 10 5 7.6 L;e 18 10 5 7.6 L;e 4.4 10 2.8 5 K;e 17.6 10 2.8 5 K;e 11 9 7 8 B;r 8.6 12 5 13 B 2;p 6,15 8.4,15 7,20 W;p 13.6,15 16,15 15,20 W|8 8 1.6;14 8 1.6
Hippo Face|Nature|e 11 8 8 7.6 P;e 4 2.6 2.6 2.6 P;e 18 2.6 2.6 2.6 P;e 11 17 11 7.4 K;e 7 15 1.6 1.4 M;e 15 15 1.6 1.4 M;r 6.6 20 3 3 W;r 12.4 20 3 3 W|7.6 7 1.7;14.4 7 1.7
Pelican|Nature|e 13 15 8 6.6 W;l 3.4 8,13 8,4 W;e 8 4 3.6 3.4 W;p 6,4 -1,8 0,14 7,13 O;p 6,3 -1,7 0,9 7,7 Y;l 2 12,20 12,25 O;l 2 16,20 16,25 O;e 16 14 4.6 3.4 L|8.4 3.6 1.4
Dragonfly|Nature|r 9.8 4 2.6 21 V 1.2;e 5 9 5.4 2.6 S;e 17 9 5.4 2.6 S;e 5.6 14 5 2.4 B;e 16.4 14 5 2.4 B;e 11 4 3.6 3.4 V|9.4 3.4 1.5;12.6 3.4 1.5
Traffic Cone|Objects|p 9.4,1 12.6,1 18,21 4,21 O;p 8,7 14,7 15.2,11 6.8,11 W;p 5.7,15 16.3,15 17.2,18 4.9,18 W;r 0 21 22 3.6 O 1|
Fire Hydrant|Objects|r 5 6 12 17 R 1;e 11 6.4 6 5 R;r 9.6 0 3 3 M;r 3 7 16 2.6 M;r 1 12 20 5 M 1;e 11 14.4 3.4 3.4 Y;r 3 22 16 3 M|
Street Lamp|Objects|r 9.6 8 2.8 16 H;r 6 23 10 2.4 H;p 6,2 16,2 14.4,10 7.6,10 Y;p 4,3 11,-1 18,3 H;r 7 10 8 2 H;ml 2 10,14 5,14 H|
Signpost|Objects|r 9.6 0 3 25 J;p 3,2 17,2 21,5 17,8 3,8 G;p 19,10 5,10 1,13 5,16 19,16 Y;r 5 22.6 12 2.4 D|
Vending Machine|Objects|r 2 0 18 25 R 1;r 4 2.4 9.6 14 S;r 15 3 3.4 8 W;r 4 19 10 4 X;r 5 4 2 4 Y;r 8 4 2 4 G;r 10.8 4 2 4 O;r 5 10 2 4 G;r 8 10 2 4 O;r 10.8 10 2 4 Y|
Arcade Machine|Objects|p 3,0 19,0 19,12 21,15 21,25 1,25 1,15 3,12 P;r 5 1 12 2.6 Y;r 5 5 12 7.4 X;r 7 7 3 3 G;r 12 7.6 3 3 R;p 3,13 19,13 21,16 1,16 K;e 6 15 1.4 1.4 R;r 7 19 8 4 Y|
Gumball Machine|Objects|e 11 8 9 8 S;e 7 9 2 2 R;e 11.4 6 2 2 Y;e 15 9.6 2 2 G;e 11 11.6 2 2 K;p 4,15 18,15 19,24 3,24 R;r 8.6 17.6 5 4 Y;r 7 -1 8 2.4 R|
Snow Globe|Objects|e 11 9.6 9.6 9.6 S;p 3,14 19,14 16,18.6 6,18.6 W;p 11,3 15.4,9 6.6,9 D;p 11,6 17,14.6 5,14.6 D;p 4,18 18,18 21,24 1,24 J;r 7 20 8 2.4 Y|
Gramophone|Objects|p 6,0 20,-1 22,9 13,11 11,9 Y;e 14.6 4.6 7 4.6 Y;e 15.6 4.4 3.8 2.4 O;l 2.6 11,9 6,14 O;r 2 16 18 7 J 1;e 11 15.6 8 2 X;r 1 22 20 2.6 M|
Cassette Tape|Objects|r 0 3 22 16 O 2;r 3 5 16 9 W 1;e 7 9.6 2.6 2.6 X;e 15 9.6 2.6 2.6 X;p 5,19 6.6,15.4 15.4,15.4 17,19 X|
Cuckoo Clock|Objects|p 0,9 11,0 22,9 R;r 3 8 16 11 J;e 11 13.6 4.8 4.8 C;l 1.6 11,14 11,10.6 X;l 1.6 11,14 14,14 X;r 9.6 3.6 3 3 Y;l 1.8 7,19 7,24 Y;l 1.8 15,19 15,24 Y;e 7 24 1.8 2 G;e 15 24 1.8 2 G|
Wizard Hat|Objects|p 5,18 9,5 16,0 14,7 18,18 P;e 11 19.4 11 3.6 P;p 5,15.6 17.4,15.6 18,18.6 4.4,18.6 Y;e 10.4 10.6 1.7 1.7 Y;e 13 5.6 1.4 1.4 Y|
Viking Helmet|Objects|e 11 13 8 8.6 L;r 0 14 22 9 x;r 2.4 13 17.2 4 Y 1;r 9.8 4.6 2.6 9 Y;mp 4,12 -1,8 0,0 3,6 7,8 C;r 9.6 16 3 5 L|
Knight Helmet|Objects|e 11 9 8.6 9 L;r 2.4 9 17.2 13 L 2;r 4 9.4 14 2.8 X;r 9.8 9 2.6 12 H;e 6 17 1.2 1.2 X;e 16 17 1.2 1.2 X;p 11,3 8,-1 18,-1 21,8 17,4 R|
Pirate Hat|Objects|p 0,15 4,8 11,2 18,8 22,15 11,19 X;r 1 13.4 20 3 Y 1;e 11 8.4 2.8 2.8 W;r 9.6 10 3 2.4 W|
Sombrero|Objects|e 11 15 11 5 Y;e 11 14 7 3 R;p 6,14 8,3 14,3 16,14 Y;r 6.6 9.6 9 2.8 G;e 11 3.4 3 2 Y|
Chef Hat|Objects|e 5.6 7 5.6 5.6 W;e 16.4 7 5.6 5.6 W;e 11 5 6 5.4 W;r 4 8 14 10 W;r 4 17 14 5 S 1|
Party Hat|Objects|p 11,2 19,23 3,23 B;e 11 2.4 3 3 Y;l 2.4 9,9 14,11 K;l 2.4 7,14 16,17.4 Y;l 2.4 5,19 14,22 K|
Dumbbell|Objects|r 5 10 12 3 L;r 3 4 4.4 15 R 1;r 14.6 4 4.4 15 R 1;r 0 7 3.4 9 H 1;r 18.6 7 3.4 9 H 1|
Kettlebell|Objects|a 11 7 5.6 180 360 3 H;l 3 5.4,7 6,12 H;l 3 16.6,7 16,12 H;e 11 16 9.4 8.4 R;e 11 16 4 4 W|
Whistle|Objects|r 6 5 16 6 R 1;e 7.4 12.6 7.4 7.4 R;e 7.4 12.6 3.2 3.2 W;r 12 3 4 4 X;l 2 1,8 0,1 6,1 Y|
Campfire|Nature|p 11,0 17,8 18,14 14,19 8,19 4,14 6,7 8,9 R;p 11,6 14.6,12 13.6,18 8.4,18 7.4,12 Y;l 3.2 2,22 20,18 J;l 3.2 2,18 20,22 T|
Camp Lantern|Objects|a 11 6 6 180 360 1.8 H;r 6 4 10 4 G 1;r 5 8 12 11 Y;r 4 7.4 14 2.4 G;r 4 18 14 5 G 1;p 11,10 14,15 11,18 8,15 O|
Binoculars|Objects|r 1 9 9 13 H 2;r 12 9 9 13 H 2;r 3 3 6 7 X 1;r 13 3 6 7 X 1;r 9 8 4 6 X;e 5.5 18 3 3 S;e 16.5 18 3 3 S|
Water Bottle|Objects|r 5 6 12 19 B 3;r 8 0 6 4 N 1;r 7 3.6 8 3 W;r 5 12 12 6 W;p 11,12.6 13,16 9,16 S|
Surfboard|Objects|e 11 12.5 6 12.5 V;r 9.8 1 2.6 23 Y;p 5,8 17,5 17,9 5,12 K|
Beach Ball|Objects|e 11 11 11 11 W;p 11,11 4,2 11,0 18,2 R;p 11,11 22,7 22,15 18,20 Y;p 11,11 13,22 6,21 2,17 B;e 11 11 2 2 W|
Space Shuttle|Travel|p 11,0 15,6 15,20 7,20 7,6 W;p 7,11 7,20 0,20 B;p 15,11 15,20 22,20 B;r 9.4 6 3.4 3 X;r 8 20 6 2 H;p 7.6,22 14.4,22 11,26 O|
Moon Rover|Travel|r 3 9 16 6 W 1;r 5 4 7 6 S 1;l 1.8 16,9 16,2 H;p 13,0 20,0 18,3 15,3 Y;e 4 18.6 3.6 3.6 H;e 11 18.6 3.6 3.6 H;e 18 18.6 3.6 3.6 H|
Toothpaste|Objects|p 4,7 18,7 16,21 6,21 V;r 3 4 16 4 W;r 8 21 6 4 R 1;p 5,12 17.4,10 17,14 5.6,16 W|
Hair Dryer|Objects|e 8 7.6 8 7 K;p 10,1 22,3 22,12 10,14 K;r 19.6 2.6 2.6 10 X;p 6,13 12,13 11,24 7,24 P;e 8 7.6 3.4 3.2 W|
Perfume|Objects|r 2 10 18 15 K 3;r 8 5 6 6 Y;r 6.6 0 9 5.4 P 1;r 5 14 12 7 W 1|
Bow Tie|Objects|p 0,4 11,9 11,13 0,19 R;p 22,4 11,9 11,13 22,19 R;r 8.4 7.6 5.4 8 M 1;e 4 9 1.4 1.4 W;e 4 14 1.4 1.4 W;e 18 9 1.4 1.4 W;e 18 14 1.4 1.4 W|
Mitten|Objects|r 5 0 13 18 B 6;p 6,9 0,8 0,13 6,17 B;r 5 17 13 6 W 1;p 8,8 11.4,5 15,8 11.4,12 W|
Sweater|Objects|r 5 2 12 20 G;p 6,2 0,7 1,19 5,19 5,9 G;p 16,2 22,7 21,19 17,19 17,9 G;r 7.6 0 7 3 D;r 5 9 12 3 W;r 5 13 12 2.6 R;r 5 20 12 3 D;r .6 17 4.6 3 D;r 17 17 4.6 3 D|
Rain Boot|Objects|p 4,0 14,0 14,14 21,16 22,22 4,22 Y;r 3 0 12 3 O;r 4 21 18 3 O;r 6 6 5 5 R|
Bonsai|Nature|e 6 6 6 4 G;e 16 5 6 4.4 D;e 11 2.6 5 3 G;l 3 11,18 9,13 13,9 J;l 2.2 11,12 6,8 J;p 2,18 20,18 18,24 4,24 B;r 1 17 20 2.4 N|
Mushroom House|Places|e 11 8 11 8.6 R;r 0 10 22 9 x;r 0 8 22 3 R 1;p 5,11 17,11 18.6,24 3.4,24 C;r 8.6 16 5 8.4 J 2;e 6 6 2 1.8 W;e 15 4.6 2.2 2 W;r 14.4 13 2.6 3 S|
Acorn|Nature|e 11 14 8 10.4 T;e 11 7.4 10.6 5.6 J;r 9.8 -1 2.6 4 J;e 8 15 1.6 4 C|
Daisy|Nature|r 9.8 12 2.6 13 G;p 11,21 4,16 3,20 D;p 11,21 18,16 19,20 D;e 11 3 2.8 3.4 W;e 11 13 2.8 3.4 W;e 5.6 8 3.4 2.8 W;e 16.4 8 3.4 2.8 W;e 7 4.4 2.8 2.8 W;e 15 4.4 2.8 2.8 W;e 7 11.6 2.8 2.8 W;e 15 11.6 2.8 2.8 W;e 11 8 3 3 Y|
Tree Stump|Nature|p 4,6 18,6 19,17 22,23 14,21 8,21 0,23 3,17 J;e 11 6 7.6 4.6 C;e 11 6 4.4 2.6 T;p 17,12 22,8 22,12 18,15 G|
Veggie Truck|Travel|r 0 6 14 11 G 1;r 14 9 8 8 Y 1;r 16 10.6 5 3 S;e 5 18 3 3 X;e 17 18 3 3 X;e 3.6 6 2.6 2.6 I;e 7.4 5 2.6 2.6 I;e 11 6 2.6 2.6 I|
Treehouse|Places|r 9 13 4 12 J;e 4 9 4.6 5 G;e 18 9 4.6 5 G;e 11 4 8 4.4 G;r 5 8 12 8 T;p 3,8.6 11,2 19,8.6 R;r 9.4 11 3.4 5 J;r 3 15.6 16 2 J|
Paper Boat|Travel|p 0,13 22,13 17,21 5,21 R;p 11,1 18,13 4,13 W;p 11,1 11,13 4,13 S;r 0 21 22 3 B|
Football Goal|Places|r 0 3 22 2.6 W;r 0 3 2.6 18 W;r 19.4 3 2.6 18 W;r 2.6 5.6 16.8 13 S;r 0 19 22 4 G;e 11 15.6 3.4 3.4 X|
Clownfish|Nature|e 10 11 10 7 O;p 17,11 23,5 23,17 O;p 7,4 14,1 14,6 O;r 5.6 4 2.8 14 W;r 12 4.6 2.8 12.6 W;p 8,17 13,21 14,16 O|3.4 9.6 1.6
Woodpecker|Nature|r 17 0 5 25 J;e 11 13 5 8 X;e 11 5.4 4.6 4.4 W;p 7,4 11,-2 16,3 R;p 14.6,4 18,5.4 14.6,7 Y;e 9.4 14 2.4 5 W;p 8,20 13,20 14,25 10,25 X|12 5 1.4
Robot Dog|Objects|r 7 9 12 7 L 1;r 0 2 10 9 B 1;r 1 5 7 3 X;r 8 15 3 7 H;r 15.6 15 3 7 H;l 2 18,10 21,5 R;r 1.4 -1 2.6 4 R;r 10 11 6 3 Y|
Tyre Swing|Objects|r 9.8 0 2.6 9 T;e 11 16 8.6 8.6 X;e 11 16 4 4 x;a 11 16 6.4 200 340 1.6 L|
"""


def parse(line):
    t, group, shapes, eyes = line.split("|")
    return t, group, [s.strip() for s in shapes.split(";") if s.strip()], [[float(v) for v in e.split()] for e in eyes.split(";") if e.strip()]


def render(shapes, k=30, pad=4):
    im = Image.new("RGBA", ((22 + 2 * pad) * k, (27 + 2 * pad) * k)); d = ImageDraw.Draw(im)
    def put(s, mir):
        op, *a = s.split()
        num = lambda v: float(v)
        fx = lambda x: ((22 - x if mir else x) + pad) * k
        fy = lambda y: (y + pad) * k
        rad = 0
        if op == "r":
            a = [q for v in a for q in v.split(",")]        # "9,19 4 6" reads the same as "9 19 4 6"
            if len(a) == 6: rad = num(a.pop())
        c = a.pop(); col = (0, 0, 0, 0) if c == "x" else C[c]
        pts = [tuple(map(num, v.split(","))) for v in a if "," in v]; P = [(fx(x), fy(y)) for x, y in pts]
        if op == "e":
            x, y, rx, ry = map(num, a); d.ellipse((min(fx(x - rx), fx(x + rx)), fy(y - ry), max(fx(x - rx), fx(x + rx)), fy(y + ry)), fill=col)
        elif op == "r":
            x, y, w, h = map(num, a); d.rounded_rectangle((min(fx(x), fx(x + w)), fy(y), max(fx(x), fx(x + w)), fy(y + h)), rad * k, fill=col)
        elif op == "p":
            d.polygon(P, fill=col)
        elif op == "l":
            w = num(a[0]) * k; d.line(P, fill=col, width=int(w), joint="curve")
            for x, y in P: d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=col)
        elif op == "a":
            x, y, r, f, t, w = map(num, a); R = r + w / 2; d.arc((fx(x - R), fy(y - R), fx(x + R), fy(y + R)), f, t, fill=col, width=int(w * k))
    for s in shapes:
        if s[0] == "m": put(s[1:], False); put(s[1:], True)
        else: put(s, False)
    return im, k, pad


if __name__ == "__main__":
    out = sys.argv[1]; info = {}
    for line in PICS.strip().splitlines():
        t, group, shapes, eyes = parse(line)
        im, k, pad = render(shapes); x0, y0, x1, y1 = im.getbbox(); n = t.lower().replace(" ", "_")
        im.crop((x0, y0, x1, y1)).save(os.path.join(out, n + ".png"))
        info[n] = {"title": t, "group": group, "e": [[((x + pad) * k - x0) / (x1 - x0), ((y + pad) * k - y0) / (y1 - y0), s] for x, y, s in eyes]}
    json.dump(info, open(os.path.join(out, "own_eyes.json"), "w")); print(len(info), "pictures")
