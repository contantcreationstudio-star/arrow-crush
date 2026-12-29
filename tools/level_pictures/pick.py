import json,sys,os,random,colorsys
sys.argv=[sys.argv[0],sys.argv[1],'22']; T=sys.argv[1]
src=open(T+'/quant2.py').read(); src=src[:src.index('if __name__=="__main__"')]; src=src.replace("def conv(p):","def conv(p,EY=True):").replace("eyes=[]\n    for i in dark:","eyes=[]\n    if not EY: dark=[]\n    for i in dark:")
exec(src)
HARD='''fireworks field_hockey ice_hockey admission_tickets party_popper volleyball wind_chime mirror_ball softball sports_medal flying_disc fishing_pole japanese_dolls skis badger bat beaver boar blowfish eagle empty_nest front-facing_baby_chick hyacinth otter phoenix_bird poodle rat ox shamrock skunk white_flower whale evergreen_tree pirate_flag bagel bento_box burrito curry_rice cut_of_meat dango dumpling falafel flatbread fork_and_knife_with_plate fortune_cookie fried_shrimp mate moon_cake oden pie pouring_liquid shallow_pan_of_food squid stuffed_flatbread takeout_box teacup_without_handle shrimp accordion alembic bar_chart camera_with_flash card_file_box card_index clamp clutch_bag control_knobs door elevator fax_machine flute keyboard label lab_coat mans_shoe military_helmet newspaper notebook notebook_with_decorative_cover nut_and_bolt old_key optical_disk pager postbox receipt megaphone safety_pin sari satellite_antenna soap spiral_calendar spiral_notepad trackball video_camera womans_clothes womans_sandal shower alien_monster goblin grinning_cat smiling_cat_with_heart-eyes partying_face articulated_lorry brick bus_stop light_rail monorail canoe cloud cloud_with_lightning_and_rain cloud_with_snow convenience_store department_store closed_umbrella ferry full_moon_face horizontal_traffic_light houses metro minibus mountain snow-capped_mountain mountain_railway national_park office_building oncoming_bus ship motor_boat post_office rock shooting_star small_airplane snowman_without_snow stadium station suspension_railway trolleybus timer_clock sun_behind_rain_cloud glowing_star moai anatomical_heart lungs star-struck zipper-mouth_face egg'''.split()
# only if needed to reach 500, best first
SOFT='''dragon_face nest_with_eggs donkey hippopotamus water_buffalo dodo meat_on_bone potato pig_nose face_with_monocle house_with_garden oncoming_taxi speedboat tram aerial_tramway hear-no-evil_monkey coat fish_cake_with_swirl baby_bottle rhinoceros computer_disk cityscape kimono salt lotion_bottle ballet_shoes'''.split()
HARD+='''ewe water_pistol file_cabinet computer_mouse see-no-evil_monkey orangutan oil_drum one-piece_swimsuit round_pushpin pot_of_food olive oyster rice_cracker roasted_sweet_potato ginger_root fondue green_apple pool_8_ball oncoming_automobile'''.split()
EXTRA='''cold_face hot_face skull money-mouth_face sleeping_face face_with_tears_of_joy heart_on_fire sparkling_heart exploding_head chess_pawn spade_suit club_suit recycling_symbol mechanical_arm bug beverage_box zebra spider headphone broom maracas wheel ring_buoy tokyo_tower potted_plant studio_microphone fountain first_quarter_moon crayon nauseated_face face_with_medical_mask astonished_face ferris_wheel smiling_face_with_hearts satellite airplane_departure fly pill'''.split()
ok=json.load(open(T+'/fe/ok.json')); pool=json.load(open(T+'/fe/pool.json'))
bad=[n for n in HARD+SOFT if n not in ok]; print('not in list',bad)
base=[n for n in ok if n not in HARD and n not in SOFT]; soft=[n for n in SOFT if n in ok]
print('good',len(base),'soft',len(soft))
allg={os.path.basename(f)[:-5]:json.load(open(f,encoding='utf-8'))['group'] for f in glob.glob(T+'/fe/svg/*.json')}
for n in EXTRA: pool[n]=allg[n]
assert not set(EXTRA)&set(base+soft)
sel=(base+EXTRA+soft)[:500]; print('unused soft',(base+EXTRA+soft)[500:])
SEEDS={'strawberry','watermelon','kiwi_fruit','game_die','bowling'}; NO={'butterfly','honeybee','leopard','moose','donkey'}
FACE=lambda n:n.endswith('_face') or n in('fox','frog','lion','panda','koala','raccoon','owl','bear','wolf','hamster','polar_bear','penguin','octopus','crab','lobster','ghost','moai')
NICE={'automobile':'Car','deciduous_tree':'Tree','lady_beetle':'Ladybug','billed_cap':'Cap','thong_sandal':'Slipper','wastebasket':'Dustbin','rescue_workers_helmet':'Safety Helmet','globe_showing_asia-australia':'Earth','sport_utility_vehicle':'Jeep','game_die':'Dice','red_heart':'Heart','ear_of_corn':'Corn','curling_stone':'Curling Stone','carousel_horse':'Carousel','smiling_face_with_heart-eyes':'Love Eyes','smiling_face_with_sunglasses':'Cool Face','smiling_face_with_halo':'Angel Face','smiling_face_with_hearts':'Loved Face','winking_face_with_tongue':'Silly Face','face_with_tears_of_joy':'Laughing Face','face_with_medical_mask':'Mask Face','face_with_monocle':'Monocle Face','money-mouth_face':'Money Face','astonished_face':'Wow Face','nauseated_face':'Green Face','cowboy_hat_face':'Cowboy','t-shirt':'T-Shirt','1st_place_medal':'Gold Medal','high_voltage':'Lightning','hot_beverage':'Coffee','cup_with_straw':'Cold Drink','soft_ice_cream':'Ice Cream Cone','ice_cream':'Ice Cream Bowl','cooking':'Fried Egg','cricket_game':'Cricket Bat','cricket':'Grasshopper','running_shirt':'Sports Vest','martial_arts_uniform':'Karate Suit','fork_and_knife_with_plate':'Plate','speaker_high_volume':'Speaker','bullseye':'Target','reminder_ribbon':'Yellow Ribbon','t-rex':'T-Rex','sauropod':'Dinosaur','two-hump_camel':'Two-Hump Camel','flag_in_hole':'Golf Flag','classical_building':'Museum','japanese_castle':'Pagoda','flying_saucer':'UFO','mechanical_arm':'Robot Arm','spiral_shell':'Sea Shell','high-heeled_shoe':'High Heel','folding_hand_fan':'Hand Fan','musical_keyboard':'Piano','desktop_computer':'Computer','locomotive':'Steam Train','police_car_light':'Siren','vertical_traffic_light':'Traffic Light','horizontal_traffic_light':'Signal','sunrise_over_mountains':'Sunrise','statue_of_liberty':'Statue','snowman':'Snowman','desert_island':'Island','passenger_ship':'Cruise Ship','fire_engine':'Fire Truck','cloud_with_lightning':'Thunder Cloud','cloud_with_rain':'Rain Cloud','bridge_at_night':'Bridge','bellhop_bell':'Desk Bell','mantelpiece_clock':'Table Clock','hourglass_done':'Hourglass','hear-no-evil_monkey':'Shy Monkey','fish_cake_with_swirl':'Fish Cake','steaming_bowl':'Noodle Bowl','leafy_green':'Lettuce','bowl_with_spoon':'Bowl','brown_mushroom':'Brown Mushroom','telephone_receiver':'Phone Receiver','ring_buoy':'Life Ring','aerial_tramway':'Cable Car','mountain_cableway':'Ropeway','oncoming_taxi':'Yellow Taxi','potted_plant':'Plant Pot','first_quarter_moon':'Half Moon','airplane_departure':'Take-Off','person':'Person','magnifying_glass_tilted_left':'Magnifying Glass','beach_with_umbrella':'Beach','tokyo_tower':'Tower','flying_disc':'Frisbee','jack-o-lantern':'Pumpkin','heart_with_arrow':'Heart Arrow','heart_with_ribbon':'Gift Heart','beverage_box':'Juice Box','salt':'Salt Shaker','bug':'Caterpillar'}
def title(n): return NICE.get(n) or ('Mailbox' if 'mailbox' in n else n.replace('_',' ').title())
out={}
for n in sel:
    ey=n in SEEDS or (n not in NO and pool[n] in('Animals & Nature','Smileys & Emotion') and n not in EXTRA or n in('bug','zebra')) or n in('crab','lobster','jack-o-lantern','teddy_bear')
    g,cs,keep,eyes=conv(f'{T}/fe/svg/png/{n}.png',ey)
    eyes=[e for e in eyes if e[2]<4.7 and (n in SEEDS or FACE(n) or e[1]<.5)]
    out[n]={"name":n,"title":title(n),"group":pool[n],"cols":g.shape[1],"rows":g.shape[0],"grid":[[keep.index(v) if v>=0 else -1 for v in r] for r in g.tolist()],"c":[cs[x] for x in keep],"e":eyes,"cells":int((g>=0).sum())}
# order: the clearest and simplest first, then mixed so that neighbours never share a kind or a main colour
def hue(n):
    r=out[n]; cnt=[sum(v==k for row in r['grid'] for v in row) for k in range(len(r['c']))]; c=shown(r['c'][cnt.index(max(cnt))]); h,s,v=colorsys.rgb_to_hsv(*[x/255 for x in c]); return 'n' if s<.25 else int(h*8)
FIRST='red_apple duck star carrot fish red_heart tulip cat_face mushroom ice_cream frog banana sun elephant strawberry automobile baby_chick watermelon pig_face house'.split()
FIRST=[n for n in FIRST if n in out]; rest=[n for n in out if n not in FIRST]; rnd=random.Random(7); rnd.shuffle(rest); order=FIRST[:]
from collections import Counter
while rest:
    left=Counter(out[n]['group'] for n in rest); last=[(out[x]['group'],hue(x)) for x in order[-3:]]
    order.append(rest.pop(max(range(len(rest)),key=lambda i:(left[out[rest[i]]['group']]/len(rest)*3-3*(out[rest[i]]['group']==last[-1][0])-1.2*sum(hue(rest[i])==h for _,h in last)))))
assert len(order)==len(set(order))==len(out)
grids=[json.dumps([out[n]['grid'],out[n]['c']]) for n in order]; assert len(set(grids))==len(grids)
# look-alikes: same outline and same colours
import itertools
def thumb(n):
    r=out[n]; a=np.full((r['rows'],r['cols'],3),255,np.uint8)
    for y,row in enumerate(r['grid']):
        for x,v in enumerate(row):
            if v>=0: a[y,x]=shown(r['c'][v])
    s=max(a.shape[:2]); p=np.full((s,s,3),255,np.uint8); p[(s-a.shape[0])//2:(s-a.shape[0])//2+a.shape[0],(s-a.shape[1])//2:(s-a.shape[1])//2+a.shape[1]]=a
    return cv2.cvtColor(cv2.resize(p,(20,20),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2LAB).astype(float)
th={n:thumb(n) for n in order}; d_=sorted((float(np.abs(th[a]-th[b]).mean()),a,b) for a,b in itertools.combinations(order,2)); print('closest pairs',[(round(x,1),a,b) for x,a,b in d_[:14]])
json.dump([out[n] for n in order],open(T+'/fe/final.json','w'))
f=ImageFont=__import__('PIL.ImageFont',fromlist=['x']); F=f.truetype('C:/Windows/Fonts/arialbd.ttf',17); K=10
for p in range(0,len(order),100):
    S=Image.new('RGB',(K*190,10*216+50),'white'); d=ImageDraw.Draw(S); d.rectangle((0,0,1900,44),fill='#6d3bd1'); d.text((16,10),f'ARROW CRUSH  -  Level {p+1} to {min(p+100,len(order))}',font=f.truetype('C:/Windows/Fonts/arialbd.ttf',24),fill='white')
    for i,n in enumerate(order[p:p+100]):
        r=out[n]; q=min(176//r['cols'],182//r['rows']); X=(i%K)*190+(190-q*r['cols'])//2; Y=50+(i//K)*216+(184-q*r['rows'])//2
        for y,row in enumerate(r['grid']):
            for x,v in enumerate(row):
                if v>=0: d.rectangle((X+x*q,Y+y*q,X+x*q+q-2,Y+y*q+q-2),fill=shown(r['c'][v]))
        for e in r['e']: R_=q*e[2]/2; cx,cy=X+e[0]*r['cols']*q,Y+e[1]*r['rows']*q; d.ellipse((cx-R_,cy-R_,cx+R_,cy+R_),fill='#26203f')
        t=f'{p+i+1}. '+title(n)[:18]; d.text(((i%K)*190+95-d.textlength(t,font=F)/2,50+(i//K)*216+190),t,font=F,fill='#3b2a7a')
    S.save(f'{T}/fe/levels_{p+1:03d}_{p+100}.png')
print(len(order),'cells',min(o['cells'] for o in out.values()),max(o['cells'] for o in out.values()))
