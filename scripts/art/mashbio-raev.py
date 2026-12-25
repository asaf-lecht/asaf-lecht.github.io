from kit import *

# First drawing: top of the column and the share preview. Second: the middle of the column.
save({
    "delet-achat": red(door(inside=person(835, 470, .98, RED) + person(900, 470, .92, RED))
                       + shape("M498,600 H560 L330,630 H190 Z", INK) + person(530, 600, 2.15), floor=470),
    "yad-al-hatzavar": red(pair(560, 520, 2.5) + shape("M500,520 H800 L390,590 H330 Z", INK) + pair(338, 592, .72, CREAM)),
})
