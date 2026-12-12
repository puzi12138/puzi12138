"""Small, deterministic SMIL overlays for the two riverside shopfronts.

Coordinates below are in source-art pixels. The underlying illustration is
never transformed. All paint servers use scene-specific names.
"""
from random import Random


def effects(name, mode, w, h):
    if name not in ("book", "lane") or mode not in ("day", "night"):
        raise ValueError("Expected book/lane and day/night")
    book, night = name == "book", mode == "night"
    W, H = ((1817 if night else 1816), 866) if book else ((1962 if night else 1964), 801)
    rng = Random(27 if book else 103)
    ns = f'river-{name}-{mode}'
    defs = []
    items = []
    add = items.append

    def fade(values, duration, offset=0, keys=""):
        times = f' keyTimes="{keys}"' if keys else ''
        return (f'<animate attributeName="opacity" values="{values}"{times} '
                f'dur="{duration}s" begin="-{offset}s" repeatCount="indefinite"/>')

    def move(kind, values, duration, offset=0, keys=""):
        times = f' keyTimes="{keys}"' if keys else ''
        return (f'<animateTransform attributeName="transform" type="{kind}" '
                f'values="{values}" dur="{duration}s" begin="-{offset}s"'
                f'{times} repeatCount="indefinite"/>')

    def paint(key, color):
        ident = ns + '-' + key
        defs.append(
            f'<radialGradient id="{ident}">'
            f'<stop stop-color="{color}"/>'
            f'<stop offset=".38" stop-color="{color}" stop-opacity=".6"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/>'
            '</radialGradient>')
        return f'url(#{ident})'

    warm = paint('warm', '#ffbd46') if night else None
    pearl = paint('pearl', '#fffac9')

    def glows(centers, fill, values, period, phase):
        body = ''.join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>'
                       for x, y, rx, ry in centers)
        add(f'<g fill="{fill}">{fade(values,period,phase)}{body}</g>')

    def sparkles(points, rgb, period, phase):
        # Stepped arms keep the glints consistent with the pixel-art highlights.
        path = ('M-1-10h2v6h1v2h2v1h5v2H4v1H2v2H1v6h-2V4h-1V2h-2V1h-5v-2'
                'h5v-1h2v-2h1Z')
        pixels = ''.join(
            f'<g transform="translate({x} {y}) scale({scale})">'
            f'<circle r="16" fill="{pearl}" opacity=".56"/>'
            f'<path d="{path}" fill="{rgb}"/></g>'
            for x, y, scale in points)
        add('<g>' + fade('0;0;.95;.32;.73;0;0', period, phase,
                         '0;.21;.28;.34;.41;.55;1') + pixels + '</g>')

    def steam(d, tone, width, arc, duration):
        # The short moving dash follows a stationary curl, so both ends fade.
        add(f'<path d="{d}" fill="none" stroke="{tone}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-dasharray="{arc} 135" stroke-dashoffset="{arc}">'
            f'<animate attributeName="stroke-dashoffset" values="{arc};-108" '
            f'dur="{duration}s" repeatCount="indefinite"/>'
            + fade('0;.5;.29;0;0',duration,0,'0;.16;.39;.66;1') + '</path>')

    def ripples(centers, period, phase, color):
        # Two interrupted ellipses and the pinprick of the impact.
        for idx, (x, y, s) in enumerate(centers):
            delay = round((phase + idx * 1.13) % period, 2)
            add(f'<g transform="translate({x} {y}) scale({s})"><g>'
                + move('scale','.14 .1;.82 .8;1.18 1.2;1.18 1.2',period,delay,'0;.22;.42;1')
                + fade('0;.82;.4;0;0',period,delay,'0;.05;.24;.42;1')
                + f'<path stroke="{color}" stroke-width="1.8" fill="none" '
                'd="M-23 0a23 5 0 0 1 40-3M22-1a23 5 0 0 1-43 3'
                'M-12 0a12 2.75 0 1 0 24 0a12 2.75 0 0 0-24 0"/>'
                '</g></g>')

    def shimmer(xys, color, period, phase):
        segments = []
        for x, y in xys:
            for dy in (0, 4, 11, 15):
                shift = rng.randint(-11, 10)
                segments.append(f'M{x+shift} {y+dy}h{rng.randint(7,25)}')
        add(f'<path d="{"".join(segments)}" stroke="{color}" stroke-width="2" '
            'fill="none">' + fade('.05;.66;.21;.52;.05',period,phase)
            + move('translate','-3 0;3 -.9;-2 .3;1 1;-3 0',period,phase)
            + '</path>')

    def leaves(paths):
        # Short wind gusts move individual leaves in arcs. Edge-on projected
        # widths and changing angles give a tumble without touching the art.
        for index, (x, y, size, travel, duration, phase) in enumerate(paths):
            body = ('M-9-1h3v-2h4v-2h5v2h5v3H6v2H4v2H0v1h-4V3h-3V1h-2Z')
            color = ('#a6c43e','#e5bb39','#80ad40','#dd9630')[index % 4]
            add(f'<g transform="translate({x} {y}) scale({size})"><g>'
                f'<animateMotion path="{travel}" dur="{duration}s" begin="-{phase}s" '
                'repeatCount="indefinite"/>'
                + fade('0;.95;.9;0;0',duration,phase,'0;.07;.67;.86;1')
                + '<g>' + move('rotate','-12;42;18;-38;-6;58;-12',duration,phase)
                + '<g>' + move('scale','1 1;1 .23;1 .92;1 .42;1 1',duration,phase)
                + f'<path fill="{color}" d="{body}"/>'
                '<path stroke="#f0e38a" stroke-width="1.25" d="M-8 1l12-2"/>'
                '</g></g></g></g>')

    def motes(locs, duration, phase):
        body = ''.join(
            f'<g transform="translate({x} {y})"><circle r="7" fill="{pearl}"/>'
            f'<rect x="-1.5" y="-1.5" width="3" height="3" fill="#ffffda"/></g>'
            for x, y in locs)
        add('<g>' + move('translate','0 0;15 -19;6 -40;23 -62', duration, phase)
            + fade('0;.75;.3;.8;0',duration,phase) + body + '</g>')

    if book:
        # The same cat and coffee cup are a pixel apart in the two drawings.
        add(f'<g transform="translate({0 if night else -1} {0 if night else -0.7})" fill="#08090c">'
            + fade('0;0;1;1;0;0;1;1;0;0',7.1,.34,
                   '0;.207;.216;.235;.244;.784;.793;.806;.815;1')
            + '<path d="M1205 542h8v5h-8ZM1215 542h5v5h-5Z"/>'
            '<path d="M1207 545h5m4 0h3" stroke="#5e5645"/></g>')
        steam('M1294 561q-2-6 2-10t-2-8q-5-5 1-10t3-9','#fff4d5',2,9,4.8)
        if night:
            glows([(87,393,60,66), (502,468,37,41), (680,468,34,38),
                   (1714,353,22,28)],warm,'.04;.27;.09;.16;.04',4.3,1.4)
            glows([(431,364,33,33),(887,446,46,45),(1178,434,40,44),
                   (1372,466,47,50)],pearl,'.04;.25;.06;.16;.04',3.6,2.2)
            sparkles([(1011,41,.77),(431,364,1.4),(1297,49,.62),
                      (1434,371,1.12)],'#fffde1',4.9,.91)
            sparkles([(978,46,.48),(1205,20,.97),(827,369,1.17),
                      (1608,66,.69)],'#fffde7',5.7,3.83)
            sparkles([(1127,371,1.3),(1261,27,.63),(490,106,.48)],
                     '#fff9c4',4.4,2.55)
            steam('M648 106q-3-10 7-20t8-21q-3-8 20-22l16-8','#c3dcff',6,19,5.3)
            steam('M1051 52q0-17 19-20t17-14q-1-7 28-15l15-8','#cee6ff',8,25,5.8)
            shimmer([(15,572),(146,579),(200,605),(268,566),(35,600)],
                    '#fff3be',2.8,.9)
            shimmer([(221,548),(304,561),(130,601),(266,592)],'#88eaff',3.1,2.3)
            shimmer([(494,789),(607,769),(727,803),(1023,822),(1384,788),
                     (1639,810)],'#ffd373',3.8,.8)
            shimmer([(376,801),(1232,784),(938,821),(1528,797)],
                    '#7af1ef',3.1,1.5)
        else:
            steam('M1049 52q0-17 19-20t17-14q-1-7 28-15l15-8','#fffdf6',6,20,6.1)
            leaves([(252,96,1.2,'M0 0c70 37 43 68 8 92s16 56 47 93s-29 108-39 133',10.1,4.6),
                    (616,157,.92,'M0 0c-76 84 95 107 59 185s-59 83 6 150',12.4,2.9),
                    (1589,212,1.05,'M0 0c90 46-43 86-14 144s95 59 58 152',9.8,7.6),
                    (832,149,.85,'M0 0c-38 54-53 72-62 120s49 85 2 145',11.4,9.0)])
            motes([(388,256),(577,189),(1516,312),(268,457)],6.7,3.3)
            motes([(306,491),(1660,406),(669,298),(1001,216)],8.1,.8)
            shimmer([(25,562),(146,580),(193,605),(301,562)],'#faffff',2.6,.3)
            shimmer([(215,547),(254,594),(313,582),(120,599)],'#f1fff0',3.4,2.5)
            sparkles([(263,554,.92),(152,603,.65),(303,581,.54)],'#fffff0',4.5,3.8)
    else:
        screen = '#363035' if night else '#0c2933'
        add(f'<g transform="translate({0 if night else 2} 0)" fill="{screen}">'
            + fade('0;0;1;1;0;0',5.73,3.2,'0;.39;.40;.427;.438;1')
            + '<path d="M1142 466h10v13h-10ZM1158 466h10v13h-10Z"/>'
            '<path stroke="#5bf5f3" stroke-width="2" d="M1144 473h6m10 0h6"/></g>')
        if night:
            # Thin, near-vertical sheets. Within each layer the paths are
            # repeated by an exact (wind, drop) vector for a seamless wrap.
            for count, drop, wind, length, width, opacity, duration in [
                    (42,260,-51,20,1.3,.22,.61),
                    (29,325,-68,32,1.8,.32,.53),
                    (14,410,-89,45,2.1,.43,.51)]:
                paths = []
                for _ in range(count):
                    x, y = rng.randrange(-320,W+485), rng.randrange(0,drop)
                    run = rng.randint(length//2,length)
                    for k in range(-2,H//drop+2):
                        tx,ty=x+k*wind,y+k*drop
                        if -70<tx<W+120 and -drop-65<ty<H+2:
                            paths.append(f'M{tx} {ty}l{run*wind/drop:.1f} {run}')
                add(f'<path d="{"".join(paths)}" fill="none" stroke="#bfe9ff" '
                    f'stroke-width="{width}" opacity="{opacity}">'
                    + move('translate',f'0 0;{wind} {drop}',duration) + '</path>')
            ripples([(113,728,.95),(372,773,1.1),(705,745,.85),
                     (990,714,.97)],2.65,.45,'#badcff')
            ripples([(547,718,.8),(1264,759,1.05),(1452,729,.89),
                     (1692,778,1.14),(1911,729,.78)],3.1,1.5,'#ffddba')
            shimmer([(346,701),(790,712),(1133,726),(1494,693),(1919,704)],
                    '#ffcc6e',2.7,.7)
            shimmer([(186,724),(597,704),(670,763),(1741,741)],'#77e1ff',3.1,2.3)
            shimmer([(1362,738),(1406,700),(1723,709),(1792,766)],
                    '#ff96ed',2.55,.75)
            glows([(54,280,65,83),(1922,278,62,79),(789,351,74,48),
                   (1138,352,68,44),(1494,362,69,70)],warm,
                  '.05;.23;.07;.14;.05',4.1,.5)
            pink = paint('mail', '#ff70ea')
            glows([(1564,223,103,60)],pink,'.04;.44;.13;.26;.04',4.2,.3)
            add('<path d="M1526 198h75q4 0 4 4v40q0 5-5 5h-74q-4 0-4-5v-40q0-4 4-4'
                'M1524 200l39 29 40-29" fill="none" stroke="#fff5fe" stroke-width="3">'
                + fade('.11;.84;.24;.58;.11',4.2,.3) + '</path>')
            glows([(1896,34,30,25)],pearl,'.02;.02;.8;.25;.02;.02',6.2,1.3)
            sparkles([(1147,470,.45),(1109,507,.54),(337,284,.72),
                      (398,76,.5)],'#dcffff',4.9,3.2)
        else:
            leaves([(172,80,1.14,'M0 0c65 19 1 93-21 119s70 85 44 142s-36 50-21 88',11.7,3.2),
                    (606,210,.94,'M0 0c46 30-1 118-12 139s25 64 48 95s-20 79-27 109',9.2,5.1),
                    (1320,174,1.05,'M0 0c-54 81 81 77 29 146s-33 64 15 131',12.7,4.1),
                    (1817,247,1.12,'M0 0c-39 44 39 109 20 153s-72 42-45 123',10.3,1.4)])
            motes([(132,294),(500,387),(743,238),(1264,324),(1808,407)],7.5,1.1)
            motes([(928,407),(415,247),(1360,380),(182,544)],6.5,4.6)
            shimmer([(1723,128),(1798,132),(1901,139)],'#ffffda',3.9,2.3)
            sparkles([(1748,128,.57),(1836,145,.62),(1912,131,.7)],'#fffde1',3.7,1)
            shimmer([(56,751),(312,726),(453,759),(712,743),(1090,769),
                     (1305,739),(1570,757),(1819,730)],'#eeffff',2.8,1.24)
            shimmer([(146,703),(408,708),(638,735),(949,714),(1176,731),
                     (1404,705),(1682,724),(1884,763)],'#ffffbd',3.55,2.77)
            sparkles([(89,761,.78),(742,739,.72),(1628,730,.91)],'#fffddd',5.12,.55)
            sparkles([(380,723,.68),(1131,766,.75),(1793,777,.81)],'#edffff',4.4,3.26)
    return ('<defs>' + ''.join(defs) + '</defs>'
            f'<g class="ambient"><g transform="scale({w / W:.9g} {h / H:.9g})">'
            + ''.join(items) + '</g></g>')
