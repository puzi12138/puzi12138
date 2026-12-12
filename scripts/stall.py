"""Independent animated details for the riverside food stall."""
from random import Random


def effects(mode):
    night = mode == "night"
    rng = Random(803)
    items = []
    add = items.append

    def tween(kind, values, period, offset, times=""):
        timing = f' keyTimes="{times}"' if times else ''
        return (f'<animate attributeName="{kind}" values="{values}" dur="{period}s" '
                f'begin="-{offset}s" repeatCount="indefinite"{timing}/>')

    def move(values, period, offset):
        return (f'<animateTransform attributeName="transform" type="translate" values="{values}" '
                f'dur="{period}s" begin="-{offset}s" repeatCount="indefinite"/>')

    add('''<defs><radialGradient id="amber"><stop stop-color="#fffade"/><stop offset=".4" stop-color="#ffcd79" stop-opacity=".48"/><stop offset="1" stop-color="#ff9d25" stop-opacity="0"/></radialGradient>
    <linearGradient id="haze" gradientUnits="userSpaceOnUse" x1="0" y1="530" x2="0" y2="433"><stop stop-color="#fffbe5" stop-opacity=".18"/><stop offset=".42" stop-color="#fff7dd" stop-opacity=".85"/><stop offset="1" stop-color="#fff6df" stop-opacity="0"/></linearGradient>
    <clipPath id="broth"><path d="M682 520h192v-75H681Z"/></clipPath>
    <clipPath id="breeze"><path d="M0 0H610L440 756H0Z"/></clipPath></defs><g class="ambient">''')
    # Steam is emitted by the broth. Each plume drifts across the pool of light,
    # expanding and dissipating as it rises under the shade.
    for i in range(6):
        x = 721 + i*15
        dur = round(3.6+rng.random()*1.8,2)
        start = round(i*.83,2)
        sign = 1 if i%2 else -1
        a = f"M{x} 530q{sign*5} -11 {sign*12} -16t0 -16t4 -16t8 -16"
        b = f"M{x} 530q{sign*-18} -9 {sign*-8} -16t{sign*3} -16t0 -16t-8 -16"
        add(f'<g clip-path="url(#broth)"><path d="{a}" stroke="url(#haze)" stroke-linecap="round" '
            f'stroke-width="{5+i%3*3}" fill="none" opacity="0">'
            + tween("d",f"{a};{b};{a}",dur,start)
            + tween("opacity","0;.58;.45;0",dur,start,"0;.19;.46;1")
            + move("0 18;-5 -6;8 -46;14 -71",dur,start) + '</path></g>')
    # Small, individually timed ripples between the skewers and mushrooms.
    for i,(x,y) in enumerate([(731,563),(768,562),(797,554),(805,559),(727,557),(792,565)]):
        add(f'<ellipse cx="{x}" cy="{y}" rx="1" ry="1.6" fill="none" stroke="#fff4be" stroke-width="1.8">'
            +tween("rx","1;5;7;7",1.56,i*.71,"0;.13;.31;1")
            +tween("opacity","0;.9;0;0",1.56,i*.71,"0;.10;.31;1")+'</ellipse>')
    for i in range(13):
        x = 735+i*4
        add(f'<path d="M{x} 629q-3-4 2-9q4 7 1 9z" fill="#82efff">'
            +tween("opacity",".05;.77;.4;.85;.11;.05",round(.8+i*.024,3),i*.11)+'</path>')
    if night:
        for i,(x,y,r) in enumerate([(773,452,88),(451,393,66),(92,366,74),(1320,600,41),(585,435,58),(1246,431,58),(291,132,86)]):
            add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#amber)">'
                +tween("opacity",".06;.2;.38;.23;.06",round(4.8+.3*i,2),i*1.1)+'</circle>')
        for i,(x,y) in enumerate([(592,16),(536,135),(331,54),(447,125),(359,150),(650,41),(137,174),(273,58)]):
            add(f'<path d="M{x} {y}v-4h2v4h4v2h-4v4h-2v-4h-4v-2Z" fill="#fffcdc">'
                +tween("opacity","0;0;.88;.25;0;0",4.9,i*.65,"0;.3;.39;.46;.57;1")+'</path>')
        for i,(x,y) in enumerate([(156,508),(232,541),(67,559),(185,577),(313,516),(222,568)]):
            add(f'<g fill="#fcde94" opacity=".32"><path d="M{x} {y}h20v3h-20ZM{x-27} {y+8}h37v2h-37Z"/>'
                +move("-7 0;12 0;-7 0",4.5,i*.72)+tween("opacity",".1;.8;.1",3.2,i*.4)+'</g>')
        for i,x in enumerate([43,321,535,607,813,969,1092,1248,1340,1445,1692]):
            y = rng.randrange(794,857)
            add(f'<path stroke="#ffd89c" stroke-width="2" d="M{x} {y}h20m-5 4h14m-40 -9h14">'
                +tween("opacity","0;.67;0;0",4.1,i*.35)+'</path>')
    else:
        for i in range(7):
            x, y = rng.randrange(0,300), rng.randrange(-160,86)
            speed = round(rng.uniform(8,14),2)
            add(f'<g clip-path="url(#breeze)"><g><path d="M-8 0l4-4h9l4 2-4 5-6 1Z" fill="#b9d347"/>'
                f'<path d="M-6 3l8-4" stroke="#638842" stroke-width="2"/>'
                f'<animateMotion path="M{x} {y}q150 130 21 223t73 202t51 222" rotate="auto" dur="{speed}s" begin="-{i*1.7}s" repeatCount="indefinite"/>'
                +tween("opacity","0;1;.91;0",speed,i*1.7,"0;.12;.83;1")+'</g></g>')
        for i,x in enumerate([53,120,238,271,198,312]):
            y = rng.randrange(524,565)
            add(f'<path d="M{x} {y}h22m-5 5h8" fill="none" stroke-width="2.5" stroke="#fffce0">'
                +tween("opacity","0;.84;0",2.84,i*.71)+move("-8 0;11 0;-8 0",3.1,i*.81)+'</path>')
    return ''.join(items)+'</g>'
