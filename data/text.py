"""새로 쓴 문장. 한 문장마다 국문, 영문, 일문. 이용 안내·산책·후기는 nomore_원본.json(지금 사이트 글)에서 가져온다."""
T=lambda ko,en,ja:{'ko':ko,'en':en,'ja':ja}
TITLE=T('노모어 nomore, 서울 연희동','nomore, Yeonhui-dong, Seoul','nomore ノーモア、ソウル延禧洞')
DESC=T('서울 연희동 언덕의 빨간 벽돌집을 고친 2인 스테이 노모어. 1층 nomore와 루프탑이 딸린 2층 nomore wander.','A two-guest stay in a restored red-brick house on the hill of Yeonhui-dong, Seoul: nomore on the first floor, nomore wander with a rooftop on the second.','ソウル・延禧洞の丘に立つ赤レンガの家を改修した2名定員のステイ。1階のnomoreと、ルーフトップ付きの2階nomore wander。')
NAV=[('story',T('이야기','Story','ものがたり')),('rooms',T('객실','Rooms','客室')),('day',T('하루','A day','一日')),('voices',T('후기','Reviews','レビュー')),('info',T('안내','Info','ご案内'))]
DOWN=T('아래로 내려 보기','Scroll down','下へ')
NAVE=dict(story='STORY',rooms='SPACES',day='HOURS',voices='REVIEWS',info='INFO')
BOOKL=T('스테이폴리오에서 예약하기','Book on STAYFOLIO','STAYFOLIOで予約する')
BOOK=T('예약하기','Book','予約する')
MENU=T('메뉴','Menu','メニュー');CLOSE=T('닫기','Close','閉じる');SKIP=T('본문으로 건너뛰기','Skip to content','本文へ')
HERO_P=T('서울 연희동 언덕의 빨간 벽돌집.<br>두 사람을 위한 객실이 층마다 하나씩 있습니다.','A red-brick house on a hill in Yeonhui-dong, Seoul.<br>One room on each floor, each for two.','ソウル・延禧洞の丘に立つ赤レンガの家。<br>各階にひとつずつ、おふたりのための客室があります。')
HERO_ALT=T('연희동 언덕의 벽돌집들 사이에 선 노모어','nomore among the brick houses on the Yeonhui-dong hill','延禧洞の丘に並ぶレンガの家々とnomore')
DAY=T('낮','Day','昼');NIGHT=T('밤','Night','夜')
LIT=T('불이 켜진 창이 노모어입니다.','The lit windows are nomore.','灯りのともる窓がnomoreです。')
F1=T('1층','1F','1階');F2=T('2층과 루프탑','2F and rooftop','2階とルーフトップ')
ST_H=T('밖은 그대로 두고,<br>안은 비웠습니다.','The outside stayed.<br>The inside was emptied.','外はそのままに、<br>内は空にしました。')
ST=[T('노모어는 1984년에 지은 3층 벽돌집을 고친 스테이입니다. 2020년 7월에 이 집을 만나 이듬해 여름에 문을 열었습니다. 레드브릭하우스 무브먼트의 첫 번째 집입니다.','nomore is a three-storey brick house from 1984, restored as a stay. We found it in July 2020 and opened the following summer. It is the first house of the Red Brick House movement.','nomoreは1984年に建てられた3階建てのレンガの家を改修したステイです。2020年7月にこの家と出会い、翌年の夏に扉を開けました。レッドブリックハウス・ムーブメントの最初の家です。'),
T('벽돌은 남기고 창과 단열을 새로 했습니다. 안쪽은 벽과 바닥을 한 가지 색으로 정리하고, 형광등 대신 간접조명과 스탠드를 두었습니다. 오래된 문은 원래 모습 그대로 남겼습니다.','The brick was kept; the windows and insulation are new. Inside, walls and floor were settled into a single colour, with indirect light and standing lamps in place of fluorescent tubes. The old doors were left as they were.','レンガは残し、窓と断熱を新しくしました。室内は壁と床をひとつの色に整え、蛍光灯の代わりに間接照明とスタンドを置いています。古い扉は元の姿のまま残しました。'),
T('더 이상 아무것도 하지 않고 싶은 곳. 노모어라는 이름은 그 마음에서 왔습니다.','A place where you want to do nothing more. That is where the name comes from.','これ以上、何もしたくなくなる場所。nomoreという名前はその気持ちから生まれました。')]
ST_D=T('디자인 이상묵, 장용해 (스테이폴리오 시절)','Design by Lee Sangmuk and Jang Yonghae, during their time at STAYFOLIO','デザイン イ・サンムク、チャン・ヨンヘ（STAYFOLIO時代）')
REC=[('out-2007',T('바깥, 2020년 7월','Outside, July 2020','外観、2020年7月')),('out-2012',T('바깥, 2020년 12월','Outside, December 2020','外観、2020年12月')),('in-2007',T('안쪽, 2020년 7월','Inside, July 2020','室内、2020年7月')),('in-2012',T('안쪽, 2020년 12월','Inside, December 2020','室内、2020年12月'))]
SPOT={'living':T('거실','Living','リビング'),'kitchen':T('부엌','Kitchen','キッチン'),'dining':T('식탁','Table','食卓'),'table':T('창가 식탁','Window table','窓辺の食卓'),'bed':T('침실','Bedroom','寝室'),'stairs':T('계단','Stairs','階段'),'glass':T('유리방','Glass room','ガラスの部屋'),'bath':T('욕실','Bath','浴室'),'entry':T('현관','Entry','玄関'),'deck':T('데크','Deck','デッキ')}
CAP={'f1-dining':T('식탁과 부엌','Table and kitchen','食卓とキッチン'),'f1-kitchen':T('부엌','Kitchen','キッチン'),'f1-bed':T('침실','Bedroom','寝室'),'f1-sofa':T('거실','Living room','リビング'),'f1-cook':T('부엌 선반','Kitchen shelf','キッチンの棚'),'f1-closet':T('옷걸이와 수건','Hangers and towels','ハンガーとタオル'),'f1-lamp':T('침대 옆 스탠드','Bedside lamp','ベッドサイドのランプ'),
'f2-roof':T('루프탑 유리방','Rooftop glass room','ルーフトップのガラスの部屋'),'f2-table':T('창가 식탁','Window table','窓辺の食卓'),'f2-living':T('거실','Living room','リビング'),'f2-bed':T('침실','Bedroom','寝室'),'f2-stairs':T('루프탑으로 오르는 계단','Stairs to the rooftop','ルーフトップへの階段'),'f2-island':T('아일랜드 부엌','Island kitchen','アイランドキッチン'),'f2-window':T('거실 창가','By the living room window','リビングの窓辺')}
ROOMS=[dict(k='f1',id='nomore',name='nomore',floor=T('1층','1F','1階'),lead='f1-dining',rate=220000,m=41,
 d=T('둥근 식탁과 부엌을 가운데 두고 거실과 침실이 양쪽 끝에 놓인 단층 객실입니다. 창 너머로 서울 풍경이 보입니다.','A single-level room with the round table and kitchen at its centre, the living room at one end and the bedroom at the other. Seoul is outside the windows.','丸い食卓とキッチンを中心に、両端にリビングと寝室を置いたワンフロアの客室です。窓の向こうにソウルの景色が見えます。'),
 has=T('부엌, 욕실, 둥근 식탁','Kitchen, bathroom, round dining table','キッチン、浴室、丸い食卓'),g=['f1-kitchen','f1-bed','f1-sofa','f1-cook','f1-closet','f1-lamp']),
 dict(k='f2',id='wander',name='nomore wander',floor=T('2층과 루프탑','2F and rooftop','2階とルーフトップ'),lead='f2-roof',rate=270000,m=44,
 d=T('아일랜드 부엌과 창가 식탁이 있는 복층 객실입니다. 침실 옆 계단을 오르면 유리방과 루프탑 데크가 나옵니다. 이 객실에 묵는 두 분만 쓰는 곳입니다.','A duplex with an island kitchen and a table by the window. The stairs beside the bedroom lead up to a glass room and a rooftop deck, for the two guests of this room only.','アイランドキッチンと窓辺の食卓があるメゾネットの客室です。寝室の脇の階段を上がると、ガラスの部屋とルーフトップデッキがあります。この客室のおふたりだけの場所です。'),
 has=T('부엌, 욕실, 루프탑 유리방과 데크','Kitchen, bathroom, rooftop glass room and deck','キッチン、浴室、ルーフトップのガラスの部屋とデッキ'),g=['f2-table','f2-living','f2-bed','f2-stairs','f2-island','f2-window'])]
L=dict(size=T('면적','Size','広さ'),guests=T('인원','Guests','定員'),bed=T('침대','Bed','ベッド'),has=T('갖춘 것','Has','設備'),time=T('입·퇴실','Times','時間'),am=T('비품','Supplies','備品'),rate=T('요금','Rate','料金'))
V=dict(guests=T('2인 (최대 2인)','2 guests (maximum 2)','2名（最大2名）'),bed=T('퀸 1개','1 queen','クイーン1台'),time=T('16:00 입실, 11:00 퇴실','Check-in 16:00, check-out 11:00','チェックイン16:00、チェックアウト11:00'))
FROM=T('1박 {}원부터','From KRW {} a night','1泊 {}ウォンから')
MORE=T('사진 {}장','{} photos','写真{}枚')
PLANHINT=T('점을 누르면 그 자리의 사진이 열립니다.','Press a dot to see that spot.','点を押すと、その場所の写真が開きます。')
PLAN=T('평면도','Floor plan','平面図')
BOOKR=T('{} 예약하기','Book {}','{}を予約する')
RATE=T('요금은 요일과 시즌에 따라 다릅니다. 비품의 브랜드와 구성은 예고 없이 바뀔 수 있습니다.','Rates vary by day and season. Brands and items may change without notice.','料金は曜日と季節により異なります。備品のブランドや内容は予告なく変わることがあります。')
DAY_H=T('빛을 따라가는 하루','A day that follows the light','光を追う一日')
DAY_P=T('오후 4시에 들어와 다음 날 11시에 나가기까지, 방에서 보내는 시간과 홍제천에서 보내는 시간이 번갈아 이어집니다.','From check-in at four to check-out at eleven the next day, hours in the room take turns with hours along the Hongjecheon stream.','午後4時に入り、翌日の11時に出るまで、部屋で過ごす時間と洪済川で過ごす時間が交互に続きます。')
NEXT=T('다음 날','Next day','翌日')
TIMES=T('시간대','Times of day','時間帯')
IN=T('방','In the room','部屋');OUT=T('동네','Neighbourhood','まち');STR=T('홍제천','Hongjecheon stream','洪済川')
# (시각, 어디, 이름, 글, 가게). 글은 베니의 디자인트립·노모어 글에서 확인한 것만
HOURS=[('16:00',IN,T('입실','Check-in','チェックイン'),T('오래된 문을 열면 둥근 식탁이 먼저 보입니다. 짐을 내려놓고 창가부터 둘러보세요.','Open the old door and the round table comes into view first. Put your bags down and start with the windows.','古い扉を開けると、まず丸い食卓が見えます。荷物を置いて、窓辺から見てまわってください。'),[]),
('18:00',IN,T('음악과 차, 노을','Music, tea and sunset','音楽とお茶、夕焼け'),T('음악을 틀고 물을 끓입니다. 에디션덴마크의 디카페인 차와 직접 내릴 원두가 준비되어 있습니다. 찻잔을 앞에 두고 창밖의 노을을 보는 동안, 서울의 시간이 천천히 느려집니다.','Put on some music and boil the water. Decaffeinated tea from Edition Denmark and coffee beans to brew yourself are ready for you. With a cup in front of you and the sunset outside the window, time in Seoul slows down.','音楽をかけて、お湯を沸かします。Edition Denmarkのデカフェティーと、自分で淹れるコーヒー豆を用意しています。カップを前に窓の外の夕焼けを眺めるうちに、ソウルの時間がゆっくりになっていきます。'),[]),
('19:00',OUT,T('연희동의 저녁','Dinner in Yeonhui-dong','延禧洞の夕食'),T('언덕을 내려가 저녁을 먹습니다. 정호영 셰프의 우동도, 화덕에서 막 구운 피자도 이 동네에 있습니다.','Walk down the hill for dinner. Chef Jung Ho-young’s udon and pizza straight from a wood-fired oven are both in this neighbourhood.','丘を下りて夕食へ。チョン・ホヨンシェフのうどんも、薪窯で焼きたてのピザも、このまちにあります。'),['우동카덴','루이지','위어도우']),
('21:00',IN,T('밤','Night','夜'),T('스탠드만 남기고 앉아 창밖의 불빛을 봅니다. 말을 줄이고 오래 앉아 있기 좋은 시간입니다.','Leave only the lamp on and look out at the city lights. A good hour to talk less and stay longer.','スタンドだけを残して、窓の外の灯りを眺めます。言葉を減らして、長く座っていたくなる時間です。'),[]),
('08:00',STR,T('아침 산책','Morning walk','朝の散歩'),T('홍제천으로 내려가 걷습니다. 달리는 사람, 산책 나온 동네 사람들과 나란히 걷는 길입니다. 봄에는 개나리와 벚꽃이 길을 따라 핍니다.','Go down to the Hongjecheon stream and walk beside the runners and neighbours out for a stroll. In spring, forsythia and cherry blossom line the path.','洪済川へ下りて歩きます。走る人、散歩に出たまちの人たちと並んで歩く道です。春にはレンギョウと桜が道沿いに咲きます。'),[]),
('10:00',IN,T('늦은 아침','Late breakfast','遅い朝食'),T('핸드드립 도구로 커피 두 잔을 내려 느지막이 아침을 차립니다. 나가서 먹고 싶은 날에는 동네 브런치 카페가 있습니다.','Make two cups with the hand-drip tools and lay a slow breakfast. On days you would rather go out, there are brunch cafés nearby.','ハンドドリップの器具で二杯を淹れ、ゆっくり朝食を並べます。外で食べたい日には、まちのブランチカフェがあります。'),['시노라 카페 연희','릿 카운터']),
('11:00',STR,T('퇴실, 천변의 점심','Check-out, lunch by the stream','チェックアウト、川辺の昼食'),T('잔을 씻어 두고 나섭니다. 반찬이 날마다 바뀌는 오쿠라에서 집밥 같은 점심을 먹고 문을 나서면 바로 홍제천 산책로입니다.','Wash the last cup and set out. After a homely lunch at Okura, where the side dishes change daily, the Hongjecheon path starts right outside the door.','カップを洗って出かけます。おかずが日替わりのokuraで家庭の味の昼食をとり、扉を出ると、そこはもう洪済川の散歩道です。'),['오쿠라','마나스','화북'])]
DAY_N=T('가게 이름을 누르면 디자인트립에 쓴 글이 열립니다. 영업시간은 가기 전에 확인해 주세요.','Each name opens its DESIGNTRIP story (in Korean). Please check opening hours before you go.','店名を押すとDESIGNTRIPの記事（韓国語）が開きます。営業時間は訪問前にご確認ください。')
HILL=T('언덕 가운데 불 켜진 집이 노모어입니다.','The lit house in the middle of the hill is nomore.','丘の真ん中、灯りのともる家がnomoreです。')
V_H=T('머문 사람들의 말','From those who stayed','滞在した方の声')
V_S=T('스테이폴리오 후기 12개 평균, 2026년 12월 31일 기준','Average of 12 STAYFOLIO reviews, as of 31 December 2026','STAYFOLIOのレビュー12件の平均、2026年12月31日時点')
SCORE=('4.79',[(T('디자인','Design','デザイン'),'4.92'),(T('친절','Kindness','親切さ'),'4.92'),(T('경험','Experience','体験'),'4.83'),(T('편의','Convenience','利便性'),'4.50')])
V_NEW=dict(room='nomore wander',date=T('2026.12','Dec 2026','2026年12月'),ko='진짜 풍경도 그렇고 숙소 분위기와 식기류들도 다양하게 있어서 다 좋았습니다.',en='The view was really something, and I liked everything: the mood of the place and the wide choice of tableware.',ja='景色はもちろん、宿の雰囲気も、いろいろ揃った食器も、すべてよかったです。')
V_N=T('후기는 원문 그대로 옮겼습니다.','Translated from the Korean originals.','韓国語の原文を翻訳しました。')
FIVE=T('공간은 만들어지는 것보다 머무른 사람들의 시간으로 조금씩 완성되는 것인지도 모르겠습니다.','Perhaps a space is not finished when it is built, but slowly, by the time people spend inside it.','空間はつくられた瞬間に完成するのではなく、そこに滞在した人々の時間によって少しずつ完成していくのかもしれません。')
FIVE_S=T('노모어 연희 5주년, 2026년 8월','On nomore’s fifth anniversary, August 2026','nomore延禧 5周年、2026年8月')
I_H=T('머물기 전에','Before you stay','ご滞在の前に')
I_P=T('스테이폴리오에 등록된 내용이며 바뀔 수 있습니다.','As listed on STAYFOLIO; policies may change.','STAYFOLIOの掲載内容に基づき、変更される場合があります。')
REF=[T('10일 전까지','10+ days','10日前まで'),T('9일 전','9 days','9日前'),T('8일 전','8 days','8日前'),T('7일 전','7 days','7日前'),T('6일 전','6 days','6日前'),T('5일 전','5 days','5日前'),T('4일 전','4 days','4日前'),T('3일 전부터','3 days or less','3日前から')]
REF_V=['100%','90%','80%','70%','60%','50%','40%',T('불가','None','不可')]
REF_H=T('체크인 며칠 전에 취소하는지에 따라 환불되는 금액','Refund by days before check-in','チェックイン何日前のキャンセルかによる払い戻し額')
REF_N=T('체크인 3일 전부터는 변경과 환불이 되지 않습니다.','From 3 days before check-in, no changes or refunds.','チェックイン3日前からは変更・払い戻しができません。')
B_H=T('두 객실은 따로 예약합니다.','The two rooms are booked separately.','ふたつの客室は別々にご予約いただけます。')
B_P=T('날짜와 요금은 스테이폴리오 예약 화면에서 확인할 수 있습니다.','Dates and rates are on the STAYFOLIO booking page.','日程と料金はSTAYFOLIOの予約画面でご確認いただけます。')
LOC=T('서울 서대문구 연희동','Yeonhui-dong, Seodaemun-gu, Seoul','ソウル市西大門区延禧洞')
CARE=T('아키레이블이 함께 돌보는 스테이','A stay looked after with ARCHILABLE','ARCHILABLEがともに見守るステイ')
DT=T('디자인트립','DESIGNTRIP','DESIGNTRIP')
PHONE=T('전화','Phone','電話');MAIL=T('이메일','Email','メール');INSTA=T('인스타그램','Instagram','Instagram')
