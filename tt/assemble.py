import math, json, sys

# One source, two remotes. Identity comes from the device's own base yaml
# conventions; everything else is shared.
DEVICES = {
    '1': dict(name='rotary-display-1', ap='Rotary-Display-1', addr='10.0.1.122', sec='rotary',
              player='media_player.club', room='CLUB', group_vol='true', has_tv='true', pick_more='true', has_home='true',
              pg='21, 22, 23', pgn='"Media", "Climate", "Blinds", "Lights"', clim='climate.aircon', tmin='16', tmax='30',
              lights='light.ckub_all', light_area='club', lights_title='CLUB LIGHTS', is_bed='false', flip='false'),
    '2': dict(name='rotary-display-2', ap='Rotary-Display-Bedroom', addr='10.0.1.50', sec='rotary2',
              player='media_player.bedroom_sonos', room='BEDROOM', group_vol='false', has_tv='false', pick_more='false', has_home='true',
              pg='23, 25, 21', pgn='"Media", "Lights", "Elsewhere", "Climate"', clim='climate.bedroom_heater_thermostat', tmin='10', tmax='25',
              lights='light.rotary_bedroom', light_area='bedroom', lights_title='BEDROOM LIGHTS', is_bed='true', flip='true'),  # mounted upside down
    # second bedside knob (display-1 hardware): clock + Bedroom now-playing only, plus a BLE proxy for Bermuda
    '1m': dict(name='rotary-display-1', ap='Rotary-Display-1', addr='10.0.1.122', sec='rotary', fn='rotary-display-1-media.yaml',
              player='media_player.bedroom_sonos', room='BEDROOM', group_vol='false', has_tv='false', pick_more='false', has_home='false',
              has_pick='false', ble=True,
              pg='23, 25, 21', pgn='"Media", "Lights", "Elsewhere", "Climate"', clim='climate.bedroom_heater_thermostat', tmin='10', tmax='25',
              lights='light.rotary_bedroom', light_area='bedroom', lights_title='BEDROOM LIGHTS', is_bed='true', flip='true'),
}
old = open('rotary-display-1.yaml').read().split('\n')
def idx(pred, start=0):
    for i in range(start, len(old)):
        if pred(old[i]): return i
    raise SystemExit('marker not found')
L = lambda a, b: '\n'.join(old[a:b])
head = L(0, idx(lambda s: s.startswith('image:')))
assert '\nlogger:\n' in head
head = head.replace('\nlogger:\n', '\nlogger:\n  hardware_uart: UART0\n', 1)
OLD_BOOT = '''  on_boot:
    priority: 800
    then:
      - output.turn_on: lcd_power
      - output.turn_on: display_reset
      - delay: 100ms
      - output.turn_off: display_reset
      - delay: 500ms
'''
assert OLD_BOOT in head
head = head.replace(OLD_BOOT, '''  on_boot:
    - priority: 800
      then:
        - output.turn_on: lcd_power
        - output.turn_on: display_reset
        - delay: 100ms
        - output.turn_off: display_reset
        - delay: 500ms
    # after LVGL is up: paint the face canvases
    - priority: -100
      then:
        - script.execute: paint_vignette
        - script.execute: paint_faces
        - script.execute: {id: paint_bg, live: false}
        - script.execute: apply_offset
        - script.execute: set_face
''')
HEAD = head
a = idx(lambda s: 'WORK ALARM POPUP' in s); b = idx(lambda s: '# --- SCREEN TIMEOUT ---' in s, a)
alarm_scripts = L(a, b)
# BÆOSOUND wordmark: BÆO in Syne Bold, SOUND in Syne Regular (its lightest), one tracked line
def wordmark(y, color, opa='100%', indent='            ', wid=None):
    lab = lambda txt, f: '{text: "' + txt + '", text_font: ' + f + ', text_letter_space: 7, text_color: ' + color + ', text_opa: ' + opa + '}'
    return (f"{indent}- obj:\n" + (f"{indent}    id: {wid}\n" if wid else "") +
            f"{indent}    align: CENTER\n{indent}    y: {y}\n{indent}    width: SIZE_CONTENT\n{indent}    height: SIZE_CONTENT\n"
            f"{indent}    bg_opa: 0\n{indent}    border_width: 0\n{indent}    pad_all: 0\n{indent}    clickable: false\n{indent}    scrollable: false\n"
            f"{indent}    layout: {{type: flex, flex_flow: ROW, flex_align_cross: END, pad_column: 7}}\n"
            f"{indent}    widgets:\n"
            f"{indent}      - label: " + lab('BÆO', 'hk_22') + "\n"
            f"{indent}      - label: " + lab('SOUND', 'hk_22l'))
a = idx(lambda s: s.startswith('  top_layer:')); b = idx(lambda s: s.startswith('  displays:'), a)
top_layer = L(a, b)
# the night clock becomes the Face A night face: dim amber on near-black
k = top_layer.index('          id: grp_night'); k = top_layer.rindex('\n      - obj:\n', 0, k) + 1
AMB1, AMB2 = '0xA7B4B1', '0x8CBDB5'   # Sea glass Night: mist clock, sea track line (was amber)
top_layer = top_layer[:k] + f"""      - obj:
          id: grp_night
          hidden: true
          align: center
          width: 480
          height: 480
          bg_color: 0x000000
          bg_opa: COVER
          border_width: 0
          radius: 0
          pad_all: 0
          scrollable: false
          scrollbar_mode: "OFF"
          widgets:
            - canvas: {{id: nt_cv, align: TOP_LEFT, x: 0, y: 0, width: 480, height: 480}}
            - label: {{id: nt_title, text: "", align: CENTER, y: -112, width: 320, height: 28, long_mode: DOT, text_align: CENTER, text_font: mr_20, text_color: {AMB2}}}
            - label: {{id: nt_artist, text: "", align: CENTER, y: -86, width: 300, height: 20, long_mode: DOT, text_align: CENTER, text_font: mr_a14, text_letter_space: 3, text_color: {AMB2}}}
            - label: {{id: night_clock_lbl, text: "--:--", align: CENTER, y: 0, text_font: mr_num, text_color: {AMB1}}}
"""
top_layer += '\n' + wordmark(120, '0x5D6B68')
a = idx(lambda s: s.startswith('spi:')); b = idx(lambda s: s.startswith('font:'), a)
display = L(a, b)
a = idx(lambda s: s.startswith('text_sensor:')) + 1
b = idx(lambda s: s.strip() == 'id: media_title', a) - 1
alarm_ts = L(a, b)
number = L(idx(lambda s: s.startswith('number:')), len(old))
number = number.replace('number:\n', '''number:
  - platform: template
    id: screen_offset_y
    name: "Screen offset Y"
    icon: "mdi:arrow-up-down"
    entity_category: config
    mode: box
    min_value: -12
    max_value: 12
    step: 1
    initial_value: 4
    optimistic: true
    restore_value: true
    unit_of_measurement: "px"
    on_value:
      then: [{script.execute: apply_offset}]
  - platform: template
    id: return_after
    name: "Return to Media after"
    icon: "mdi:timer-sand"
    entity_category: config
    mode: slider
    min_value: 5
    max_value: 120
    step: 5
    initial_value: 20
    optimistic: true
    restore_value: true
    unit_of_measurement: "s"
''', 1)

# pick-to-play: three little LPs (vinyl drawn with LVGL shapes, cover art as the label)
def lp(pid, x, d, sc, opa, which, shadow):
    I = '                    '
    rings = [d - 10 - 12 * k for k in range(8) if d - 10 - 12 * k > d * 0.6]
    out = [f"{I}- obj:", f"{I}    id: {pid}", f"{I}    align: CENTER", f"{I}    x: {x}", f"{I}    y: 4",
           f"{I}    width: {d}", f"{I}    height: {d}", f"{I}    radius: {d // 2}", f"{I}    bg_color: 0x0B0B0C",
           f"{I}    bg_opa: COVER", f"{I}    border_width: 1", f"{I}    border_color: 0x34343A", f"{I}    pad_all: 0",
           f"{I}    scrollable: false", f"{I}    opa: {opa}"]
    if shadow:
        out += [f"{I}    shadow_width: 34", f"{I}    shadow_color: 0x000000", f"{I}    shadow_opa: 55%", f"{I}    shadow_ofs_y: 6"]
    out += [f"{I}    on_click: [{{script.execute: {{id: pick_tap, which: {which}}}}}]", f"{I}    widgets:"]
    for r in rings:
        out.append(f"{I}      - obj: {{align: CENTER, width: {r}, height: {r}, radius: {r // 2}, bg_opa: 0, border_width: 1, border_color: 0xFFFFFF, border_opa: 7%, pad_all: 0, clickable: false, scrollable: false}}")
    w = int(d * 0.16)
    for a0 in (205, 25):   # soft sheen across the grooves
        out.append(f"{I}      - arc: {{align: CENTER, width: {d - 8}, height: {d - 8}, start_angle: {a0}, end_angle: {a0 + 40}, value: 0, adjustable: false, clickable: false, arc_width: {w}, arc_color: 0xFFFFFF, arc_opa: 6%, arc_rounded: false, indicator: {{arc_opa: 0}}, knob: {{bg_opa: 0}}}}")
    out.append(f"{I}      - image: {{id: {pid}_cv, src: cv_pdm_london, align: CENTER, scale: {sc}, clickable: false}}")
    h = max(4, int(d * 0.035)) // 2 * 2
    out.append(f"{I}      - obj: {{align: CENTER, width: {h}, height: {h}, radius: {h // 2}, bg_color: 0x0B0B0C, border_width: 1, border_color: 0x55555C, pad_all: 0, clickable: false}}")
    return '\n'.join(out)

PICKER = '\n'.join([
    '              - obj:', '                  id: pk_grp', '                  hidden: true', '                  align: CENTER',
    '                  width: 480', '                  height: 480', '                  bg_opa: 0', '                  border_width: 0',
    '                  pad_all: 0', '                  scrollable: false', '                  clickable: false', '                  widgets:',
    lp('pk_l', -152, 108, 0.58, '45%', -1, False), lp('pk_r', 152, 108, 0.58, '45%', 1, False),
    lp('pk_c', 0, 176, 1.0, '100%', 0, True)])


# ── Home pages (coffee-table knob): menu, Climate, Blinds, Lights, Scenes ──
# Built into both remotes but only shown where has_home is true.
I14 = '              '
def grp(gid, items):
    out = [f"{I14}- obj:", f"{I14}    id: {gid}", f"{I14}    hidden: true", f"{I14}    align: CENTER", f"{I14}    width: 480",
           f"{I14}    height: 480", f"{I14}    bg_opa: 0", f"{I14}    border_width: 0", f"{I14}    pad_all: 0",
           f"{I14}    scrollable: false", f"{I14}    clickable: false", f"{I14}    widgets:"]
    return '\n'.join(out + [f"{I14}      - {it}" for it in items])
def lbl(lid, text, font, x=0, y=0, color='0xEDF2EF', opa='100%', extra=''):
    return f'label: {{id: {lid}, text: "{text}", align: CENTER, x: {x}, y: {y}, text_font: {font}, text_color: {color}, text_opa: {opa}, text_align: CENTER, clickable: false{extra}}}'
def chip(cid, text, x, y, which, w=156, font='mr_b18'):
    # fat-finger targets: 64 px tall, fixed width, solid Night surface (selected = sea glass fill, set in home_render)
    return (f'obj: {{id: {cid}, align: CENTER, x: {x}, y: {y}, width: {w}, height: 64, pad_all: 0, ext_click_area: 8, '
            f'radius: 32, bg_color: 0x333B40, bg_opa: COVER, border_width: 1, border_color: 0x3F494E, scrollable: false, '
            f'on_click: [{{script.execute: {{id: home_tap, which: {which}}}}}], '
            f'widgets: [{{label: {{id: {cid}_l, text: "{text}", align: CENTER, text_font: {font}, text_letter_space: 1, text_color: 0xEDF2EF, clickable: false}}}}]}}')
def area(x, w, which, y=0, h=220):
    return f'obj: {{align: CENTER, x: {x}, y: {y}, width: {w}, height: {h}, bg_opa: 0, border_width: 0, pad_all: 0, scrollable: false, on_click: [{{script.execute: {{id: home_tap, which: {which}}}}}]}}'
def disc(did, x, d, which):
    return (f'obj: {{id: {did}, align: CENTER, x: {x}, y: -8, width: {d}, height: {d}, radius: {d // 2}, bg_color: 0xE3ACA4, bg_grad_color: 0x33596A, '
            f'bg_grad_dir: VER, bg_opa: COVER, border_width: {6 if d > 100 else 4}, border_color: 0x0B0D0E, pad_all: 0, scrollable: false, '
            f'on_click: [{{script.execute: {{id: home_tap, which: {which}}}}}]}}')
CAP = ', text_letter_space: 3'
def tile(tid, name, x, y, which, w=152, h=80, hidden=False):
    # a room / lamp toggle: yellow when on (set in home_render), name over a small On / Off
    return (f'obj: {{id: {tid}, {"hidden: true, " if hidden else ""}align: CENTER, x: {x}, y: {y}, width: {w}, height: {h}, radius: 24, pad_all: 0, '
            f'bg_color: 0x333B40, bg_opa: COVER, border_width: 1, border_color: 0x3F494E, scrollable: false, ext_click_area: 6, '
            f'on_click: [{{script.execute: {{id: home_tap, which: {which}}}}}], widgets: ['
            f'{{label: {{id: {tid}_n, text: "{name}", align: CENTER, y: -12, text_font: mr_b18, text_letter_space: 1, text_color: 0xEDF2EF, clickable: false}}}}, '
            f'{{label: {{id: {tid}_s, text: "Off", align: CENTER, y: 16, text_font: mr_20, text_color: 0xA7B4B1, clickable: false}}}}]}}')
T16 = ', text_letter_space: 4'
STOP_TXT = ['Closed', '25%', '50%', '75%', 'Open']
# Blinds: split screen. Two tall window panes (Sofa left, Sheer right) with the blind drawn
# down from the top to its real height; a shared scale of stops runs down the middle.
PANE_X, PANE_W, PANE_H, PANE_Y = 110, 116, 210, -20
PANE_IN = PANE_H - 4                                   # inside the 2 px border
STOP_Y = [round(PANE_Y + PANE_H / 2 - k * PANE_H / 4) for k in range(5)]   # Closed (bottom) .. Open (top)
def pane(k, x, fabric):
    return (f'obj: {{id: hb_p{k}, align: CENTER, x: {x}, y: {PANE_Y}, width: {PANE_W}, height: {PANE_H}, radius: 18, clip_corner: true, pad_all: 0, '
            f'bg_color: 0x456A78, bg_opa: 70%, border_width: 2, border_color: 0x3F494E, scrollable: false, ext_click_area: 10, '
            f'on_click: [{{script.execute: {{id: home_tap, which: {20 + k}}}}}], widgets: ['
            f'{{obj: {{id: hb_f{k}, align: TOP_MID, y: 0, width: 100%, height: 4, radius: 0, pad_all: 0, {fabric}, '
            f'border_side: BOTTOM, border_width: 4, border_color: 0xEDF2EF, clickable: false, scrollable: false}}}}, '
            f'{{obj: {{id: hb_t{k}, hidden: true, align: TOP_MID, y: 0, width: 100%, height: 3, radius: 0, pad_all: 0, bg_color: 0x8CBDB5, bg_opa: COVER, border_width: 0, clickable: false}}}}]}}')
BLINDS = ([lbl('hb_title', 'BLINDS', 'hk_16', y=-154, color='0xA7B4B1', extra=', text_letter_space: 4'),
           pane(0, -PANE_X, 'bg_color: 0x20272B, bg_opa: COVER'),          # Sofa: blackout
           pane(1, PANE_X, 'bg_color: 0xEDF2EF, bg_opa: 40%'),             # Sheer: see-through
           area(-PANE_X, 136, 20, y=126, h=80), area(PANE_X, 136, 21, y=126, h=80)]
          + [(f'obj: {{id: hb_nb{k}, align: CENTER, x: {x}, y: 110, width: 124, height: 40, radius: 20, pad_all: 0, bg_color: 0x8CBDB5, bg_opa: 0, '
              f'border_width: 0, clickable: false, scrollable: false, widgets: [{{label: {{id: hb_n{k}, text: "{n}", align: CENTER, text_font: mr_b18, '
              f'text_letter_space: 1, text_color: 0xA7B4B1, clickable: false}}}}]}}') for k, x, n in ((0, -PANE_X, 'SOFA'), (1, PANE_X, 'SHEER'))]
          + [lbl('hb_v0', '', 'mr_20', x=-PANE_X, y=148, color='0xA7B4B1'), lbl('hb_v1', '', 'mr_20', x=PANE_X, y=148, color='0xA7B4B1')]
          + [(f'obj: {{id: hb_s{k}, align: CENTER, x: 0, y: {STOP_Y[k]}, width: 94, height: 46, radius: 23, pad_all: 0, bg_color: 0x8CBDB5, bg_opa: 0, '
              f'border_width: 0, scrollable: false, ext_click_area: 4, on_click: [{{script.execute: {{id: home_tap, which: {30 + k}}}}}], '
              f'widgets: [{{label: {{id: hb_s{k}_l, text: "{STOP_TXT[k]}", align: CENTER, text_font: mr_20, text_color: 0xA7B4B1, clickable: false}}}}]}}')
             for k in range(5)])
HOME = '\n'.join([
    grp('grp_menu', [lbl('hm_cur', 'Climate', 'mr_h38', y=-4),
                     lbl('hm_prev', 'Media', 'mr_20', x=-160, y=-4, opa='40%'), lbl('hm_next', 'Blinds', 'mr_20', x=160, y=-4, opa='40%'),
                     lbl('hm_stat', '', 'mr_a14', y=38, opa='70%', extra=CAP + ', width: 340, long_mode: DOT'),
                     lbl('hm_hint', 'TURN · PRESS TO OPEN', 'mr_a14', y=92, opa='45%', extra=CAP),
                     area(-160, 120, 1), area(0, 180, 2), area(160, 120, 3)]),
    grp('grp_clim', [lbl('hc_title', 'AIRCON', 'hk_16', y=-150, color='0xA7B4B1', extra=', text_letter_space: 4'),
                     lbl('hc_big', '23', 'mr_84', y=-52),
                     f'label: {{id: hc_deg, text: "°", align: CENTER, x: 52, y: -56, text_font: mr_deg, text_color: 0xEDF2EF, clickable: false}}',
                     lbl('hc_state', 'Off · press to start', 'mr_20', y=6),
                     lbl('hc_room', '', 'mr_20', y=14, color='0xA7B4B1'),
                     chip('hc_mode', 'COOL', -95, 92, 10, w=178), chip('hc_fan', 'FAN AUTO', 95, 92, 11, w=178)]),
    grp('grp_blind', BLINDS),
    grp('grp_light', [lbl('hl_title', '${lights_title}', 'hk_16', y=-150, color='0xA7B4B1', extra=T16),
                      lbl('hl_head', 'On', 'mr_h38', y=-40),
                      lbl('hl_sub', '', 'mr_20', y=2, color='0xA7B4B1'),
                      chip('hl_scn', 'SCENES', 0, 84, 40, w=220)]
                     # bedroom: four lamp tiles instead of Scenes
                     + [tile(f'hl_t{k}', n, x, y, 60 + k, hidden=True) for k, (n, x, y) in
                        enumerate([('LAMPS', -82, 8), ('LIGHTS', 82, 8), ('LED', -82, 100), ('CANDLES', 82, 100)])]),
    # bedroom: the other rooms, tap one to toggle it, press for all off
    grp('grp_zone', [lbl('hz_title', 'ELSEWHERE', 'hk_16', y=-150, color='0xA7B4B1', extra=T16)]
                    + [tile(f'hz_t{k}', n, x, y, 70 + k, h=86) for k, (n, x, y) in
                       enumerate([('BATHROOM', -82, -52), ('OFFICE', 82, -52), ('CLUB', -82, 46), ('KITCHEN', 82, 46)])]
                    + [lbl('hz_sub', '', 'mr_20', y=128, color='0xA7B4B1')]),
    grp('grp_scene', [lbl('sc_title', 'SCENES', 'hk_16', y=-150, color='0xA7B4B1', extra=', text_letter_space: 4'),
                      disc('sc_l', -136, 88, 50), disc('sc_r', 136, 88, 52), disc('sc_c', 0, 152, 51),
                      lbl('sc_name', 'Tokyo', 'hk_32', y=100)]),
])
# page dots in an arc at the bottom, in the speedometer's gap (page 0 on the left)
DOTS = '\n'.join(
    f'{I14}- obj: {{id: hd_{i}, hidden: true, align: CENTER, x: {round(220 * math.sin(math.radians(180 - (i - 1.5) * 8)))}, '
    f'y: {round(-220 * math.cos(math.radians(180 - (i - 1.5) * 8)))}, width: 8, height: 8, radius: 4, bg_color: 0xEDF2EF, bg_opa: 26%, border_width: 0, clickable: false}}'
    for i in range(4))
H38_WORDS = 'Media Climate Blinds Lights Elsewhere Closed Open Half open 25% open 75% open 0123456789 Closing Opening Off On Bae White Tokyo Miami Santorini Soho Night'
B18_WORDS = 'SOFA SHEER SCENES LAMPS LIGHTS LED CANDLES BATHROOM OFFICE CLUB KITCHEN COOL HEAT AUTO DRY FAN QUIET LOW MEDIUM HIGH STRONG OFF Closed Open 25% 50% 75%'

faces = f"""        # ── BÆO III · Nocturne
        - obj:
            id: grp_noc
            hidden: true
            align: CENTER
            width: 480
            height: 480
            radius: 0
            bg_color: 0x050506
            bg_opa: COVER
            border_width: 0
            pad_all: 0
            scrollable: false
            scrollbar_mode: "OFF"
            widgets:
              - canvas: {{id: noc_bg, align: TOP_LEFT, x: 0, y: 0, width: 480, height: 480, image_opa: 70%}}
              - canvas: {{id: noc_vig, align: TOP_LEFT, x: 0, y: 0, width: 480, height: 480, transparent: true}}
              # home pages: a calm graphite ground over the album art, so text and buttons read
              - obj: {{id: hm_scrim, hidden: true, align: CENTER, width: 480, height: 480, radius: 0, pad_all: 0, bg_color: 0x1E2326, bg_opa: 94%, border_width: 0, clickable: false, scrollable: false}}
              - arc: {{id: noc_glow, align: CENTER, width: 462, height: 462, rotation: 270, start_angle: 0, end_angle: 360, min_value: 0, max_value: 100, value: 30, adjustable: false, clickable: false, arc_width: 12, arc_opa: 0, indicator: {{arc_width: 12, arc_color: 0xE9EDF2, arc_opa: 14%, arc_rounded: true}}, knob: {{bg_opa: 0}}}}
              - arc: {{id: noc_ring, align: CENTER, width: 462, height: 462, rotation: 270, start_angle: 0, end_angle: 360, min_value: 0, max_value: 100, value: 30, adjustable: false, clickable: false, arc_width: 2, arc_color: 0xFFFFFF, arc_opa: 12%, indicator: {{arc_width: 2, arc_color: 0xF2F4F7, arc_rounded: true}}, knob: {{bg_opa: 0}}}}
              # track progress: a faint hairline just inside the glass, hidden for radio / TV
              - arc: {{id: noc_prog, hidden: true, align: CENTER, width: 432, height: 432, rotation: 270, start_angle: 0, end_angle: 360, min_value: 0, max_value: 1000, value: 0, adjustable: false, clickable: false, arc_width: 1, arc_color: 0xFFFFFF, arc_opa: 6%, indicator: {{arc_width: 1, arc_color: 0xE9EDF2, arc_opa: 38%, arc_rounded: false}}, knob: {{bg_opa: 0}}}}
              - label: {{id: noc_clk, text: "--:--", align: TOP_MID, y: 70, text_font: hk_clock, text_letter_space: 3, text_color: 0xE9EDF2, text_opa: 75%}}
              - label: {{id: noc_room, text: "", align: TOP_MID, y: 124, width: 300, long_mode: DOT, text_align: CENTER, text_font: hk_16, text_letter_space: 4, text_color: 0xE9EDF2, text_opa: 45%}}
              - obj:
                  align: CENTER
                  y: 0
                  width: 350
                  height: SIZE_CONTENT
                  bg_opa: 0
                  border_width: 0
                  pad_all: 0
                  clickable: false
                  scrollable: false
                  layout: {{type: flex, flex_flow: COLUMN, flex_align_main: CENTER, flex_align_cross: CENTER, flex_align_track: CENTER, pad_row: 6}}
                  widgets:
                    - label: {{id: noc_title, text: "", width: 350, long_mode: WRAP, text_align: CENTER, text_font: hk_32, text_color: 0xF6F6F4}}
                    - label: {{id: noc_artist, text: "", width: 320, long_mode: DOT, text_align: CENTER, text_font: hk_16, text_letter_space: 4, text_color: 0xE9EDF2, text_opa: 75%}}
              - label: {{id: noc_num, hidden: true, text: "", align: CENTER, text_font: mr_num, text_color: 0xF6F6F4}}
"""
faces += '\n' + PICKER
faces += '\n' + HOME
faces += '\n' + wordmark(122, '0xE9EDF2', '70%', '              ', 'noc_wm')
faces += '\n' + DOTS
caps = ''.join(dict.fromkeys(" +ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789·:-'&.,!?()/°%" + "ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿßŒœ’…"))
latin = ''.join(chr(c) for c in range(0x20, 0x7f)) + 'ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿßŒœ‘’“”–—·…°'
latin_y = json.dumps(latin, ensure_ascii=False)

def build(key):
    d = DEVICES[key]
    head = HEAD
    for old_s, new_s in [('friendly_name: rotary-display-1', 'friendly_name: ' + d['name']),
                         ('  name: rotary-display-1', '  name: ' + d['name']),
                         ('ssid: "Rotary-Display-1"', 'ssid: "%s"' % d['ap']),
                         ('use_address: 10.0.1.122', 'use_address: ' + d['addr']),
                         ('!secret rotary_api_key', '!secret %s_api_key' % d['sec']),
                         ('!secret rotary_ota_password', '!secret %s_ota_password' % d['sec']),
                         ('!secret rotary_ap_password', '!secret %s_ap_password' % d['sec'])]:
        assert old_s in head, old_s
        head = head.replace(old_s, new_s)
    keys = [('player', 'player'), ('room_name', 'room'), ('group_vol', 'group_vol'), ('has_tv', 'has_tv'), ('pick_more', 'pick_more'),
            ('has_home', 'has_home'), ('has_pick', 'has_pick'), ('pg', 'pg'), ('pgn', 'pgn'), ('clim', 'clim'), ('tmin', 'tmin'), ('tmax', 'tmax'),
            ('lights', 'lights'), ('light_area', 'light_area'), ('lights_title', 'lights_title'), ('is_bed', 'is_bed'), ('flip', 'flip')]
    head = head.replace('substitutions:\n', 'substitutions:\n' + ''.join(
        "  %s: '%s'\n" % (k, d.get(v, 'true') if v == 'has_pick' else d[v]) for k, v in keys), 1)
    body = open('tt/body.yaml').read().replace('@@ALARM_SCRIPTS@@', alarm_scripts)
    tail = (open('tt/tail.yaml').read().replace('@@FACES@@', faces).replace('@@CAPS@@', json.dumps(caps, ensure_ascii=False))
            .replace('@@LATIN@@', latin_y)
            .replace('@@H38@@', json.dumps(''.join(sorted(set(H38_WORDS))), ensure_ascii=False))
            .replace('@@B18@@', json.dumps(''.join(sorted(set(B18_WORDS))), ensure_ascii=False)).replace('@@ALARM_TEXT_SENSORS@@', alarm_ts).replace('@@TOP_LAYER@@', top_layer)
            .replace('@@LVGL_ROT@@', '  rotation: 180\n' if d['flip'] == 'true' else ''))
    out = head + '\n' + body + '\n' + display + '\n' + tail + '\n' + number + '\n'
    assert '@@' not in out, [l for l in out.split('\n') if '@@' in l]
    if d.get('ble'):
        assert '\nesp32:\n' in out
        out = out.replace('\nesp32:\n', '\nesp32:\n  flash_size: 16MB\n', 1)
        out += '\n# listen-only BLE proxy (Bermuda); needs the 16MB layout, first flash over USB\nesp32_ble_tracker:\n  scan_parameters: {active: false}\nbluetooth_proxy:\n  active: false\n'
    fn = d.get('fn', d['name'] + '.new.yaml')
    open(fn, 'w').write(out)
    print(fn, len(out.split('\n')), 'lines')

for key in (sys.argv[1:] or sorted(DEVICES)):
    build(key)
