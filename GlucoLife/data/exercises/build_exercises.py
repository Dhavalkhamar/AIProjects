"""Build exercises.json / exercises.csv: 100 exercises (40 cardio, 30 strength,
30 mind-body) for the GlucoLife Move tab.

Fields: name, category, intensity (Easy / Moderate / Vigorous), minutes,
equipment, setting, low_impact, after_meal (good for a short walk-style session
after eating), steps. Safety tips are added by rules below, so every exercise
gets the same diabetes guidance for its type.
"""
import csv, json, re, sys
from collections import Counter

def E(name, intensity, minutes, equipment, setting, low_impact, steps, after_meal=False, balance=False, head_down=False):
    return dict(name=name, intensity=intensity, minutes=minutes, equipment=equipment, setting=setting,
                low_impact=low_impact, after_meal=after_meal, balance=balance, head_down=head_down, steps=steps)

CARDIO = [
E("Brisk walk", "Moderate", 30, "None", "Outdoors", True, ["Start with 5 minutes at an easy pace.", "Speed up until you can talk but not sing.", "Swing your arms and keep your head up.", "Slow down for the last 5 minutes."], after_meal=True),
E("After-meal walk", "Easy", 15, "None", "Anywhere", True, ["Start within 30 minutes of finishing your meal.", "Walk at a comfortable pace, indoors or out.", "Aim for 10 to 15 minutes; even 5 minutes helps."], after_meal=True),
E("Indoor walking workout", "Easy", 20, "None", "Home", True, ["March in place for 2 minutes to warm up.", "Alternate side steps, step-touches and knee lifts, 1 minute each.", "Add arm reaches overhead to raise the effort.", "Finish with 2 minutes of slow marching."], after_meal=True),
E("Nordic walking", "Moderate", 30, "Walking poles", "Outdoors", True, ["Hold the poles lightly with the tips angled back.", "Plant each pole as the opposite foot lands.", "Push back through the poles to use your arms and upper back.", "Keep a brisk, even rhythm."]),
E("Incline treadmill walk", "Moderate", 25, "Treadmill", "Gym", True, ["Walk 5 minutes flat at an easy pace.", "Raise the incline to 5 to 8% at a pace you can hold.", "Don't hold the handrails; swing your arms instead.", "Lower the incline for a 5-minute cool-down."]),
E("Walk-jog intervals", "Vigorous", 25, "Running shoes", "Outdoors", False, ["Walk briskly for 5 minutes.", "Jog for 1 minute, then walk for 2 minutes.", "Repeat 5 times.", "Walk slowly for 5 minutes to finish."]),
E("Easy jog", "Vigorous", 25, "Running shoes", "Outdoors", False, ["Walk 5 minutes to warm up.", "Jog at a pace where you can still speak in short sentences.", "Land softly under your hips with short steps.", "Walk 5 minutes to cool down."]),
E("Stationary bike, steady", "Moderate", 30, "Exercise bike", "Home or gym", True, ["Set the seat so your knee is slightly bent at the bottom.", "Pedal easily for 5 minutes.", "Add resistance until breathing is quicker but steady.", "Ease off for the last 5 minutes."], after_meal=True),
E("Bike intervals", "Vigorous", 20, "Exercise bike", "Home or gym", True, ["Warm up for 5 minutes.", "Pedal hard for 30 seconds, then easy for 90 seconds.", "Repeat 6 times.", "Cool down for 5 minutes."]),
E("Outdoor cycling", "Moderate", 40, "Bicycle and helmet", "Outdoors", True, ["Check tires and brakes, and wear a helmet.", "Ride on flat routes at a steady pace to start.", "Add gentle hills as fitness improves.", "Carry water and a fast-acting carb."]),
E("Recumbent bike", "Easy", 20, "Recumbent bike", "Gym", True, ["Sit back with your back supported.", "Pedal at an easy, steady pace.", "Raise resistance a little every 5 minutes if it feels easy."], after_meal=True),
E("Elliptical trainer", "Moderate", 25, "Elliptical", "Gym", True, ["Stand tall and hold the moving handles.", "Warm up for 5 minutes at low resistance.", "Raise resistance to a steady, breathy effort.", "Cool down for 5 minutes."]),
E("Rowing machine, steady", "Moderate", 20, "Rowing machine", "Gym", True, ["Push with your legs first, then lean back slightly, then pull the handle to your ribs.", "Return in reverse: arms, body, then legs.", "Keep a smooth rhythm of about 20 strokes a minute."]),
E("Rowing intervals", "Vigorous", 15, "Rowing machine", "Gym", True, ["Row easily for 4 minutes.", "Row hard for 1 minute, then easy for 1 minute.", "Repeat 4 times.", "Row easily for 3 minutes."]),
E("Swimming laps", "Moderate", 30, "Pool and goggles", "Pool", True, ["Swim one easy length, then rest as needed.", "Mix strokes you're comfortable with.", "Build up to swimming steadily for 20 minutes."]),
E("Water walking", "Easy", 30, "Pool", "Pool", True, ["Walk across the shallow end in chest-deep water.", "Swing your arms as you would on land.", "Try walking backward and sideways for variety."], after_meal=True),
E("Aqua aerobics class", "Moderate", 40, "Pool", "Pool", True, ["Join a beginner water-fitness class.", "Follow the instructor's moves at your own range.", "The water supports your joints and adds gentle resistance."]),
E("Stair climbing", "Vigorous", 15, "Stairs", "Anywhere", False, ["Walk up one flight at a steady pace, holding the rail.", "Walk down slowly to recover.", "Repeat for 10 to 15 minutes."]),
E("Bottom-stair step-ups", "Moderate", 10, "One stair or a sturdy step", "Home", True, ["Step up with the right foot, then the left; step down the same way.", "Keep a steady rhythm for 1 minute, then switch the leading foot.", "Hold the rail if you need it."], after_meal=True),
E("Dance cardio", "Moderate", 30, "None", "Home", False, ["Follow an online beginner dance workout.", "Keep moving even if you skip a step.", "Lower the arms or take smaller steps to make it easier."]),
E("Bollywood dance workout", "Moderate", 30, "None", "Home", False, ["Pick a beginner Bollywood fitness video.", "Learn the arm moves first, then add the steps.", "Keep the energy up and enjoy the music."]),
E("Low-impact aerobics", "Moderate", 25, "None", "Home", True, ["Warm up with marching and arm circles.", "Do step-touches, grapevines and knee lifts, keeping one foot on the floor.", "Cool down with slow marching and stretches."]),
E("Chair cardio", "Easy", 15, "Sturdy chair", "Home", True, ["Sit tall near the front of the chair.", "March your feet, punch your arms forward and reach overhead in turn.", "Do each move for 1 minute without stopping."], after_meal=True),
E("Bodyweight HIIT circuit", "Vigorous", 15, "None", "Home", False, ["Do jumping jacks, fast feet and squat-to-reach for 30 seconds each.", "Rest 30 seconds after each move.", "Repeat the circuit 3 times. Swap jumps for step-outs to lower impact."]),
E("Jump rope intervals", "Vigorous", 12, "Jump rope", "Outdoors or garage", False, ["Jump for 30 seconds with small, quick hops.", "Rest for 60 seconds.", "Repeat 6 to 8 times."]),
E("Shadow boxing", "Moderate", 20, "None", "Home", True, ["Stand with feet staggered and hands up.", "Throw jabs and crosses for 2 minutes, then rest for 1.", "Add hooks and light footwork as you warm up."]),
E("Kickboxing cardio", "Vigorous", 30, "None", "Home or gym", False, ["Warm up with light jogging in place.", "Combine punches with front and side kicks in 3-minute rounds.", "Rest for 1 minute between rounds."]),
E("Hiking", "Moderate", 60, "Walking shoes and water", "Trails", False, ["Pick a trail you can finish comfortably.", "Take short steps uphill and slow down on descents.", "Carry water, a snack and fast-acting carbs."]),
E("Treadmill walking intervals", "Moderate", 30, "Treadmill", "Gym", True, ["Walk 5 minutes at an easy pace.", "Alternate 2 minutes brisk with 1 minute easy.", "Repeat 6 times, then cool down."], after_meal=True),
E("Movement snacks", "Easy", 3, "None", "Home or office", True, ["Every 30 minutes of sitting, stand up and move for 3 minutes.", "Walk around, climb a flight of stairs or do 10 sit-to-stands.", "Set a reminder so it becomes a habit."], after_meal=True),
E("Gardening", "Moderate", 30, "Garden tools", "Outdoors", True, ["Mix digging, raking, weeding and carrying.", "Kneel on a pad and switch tasks every 10 minutes.", "Wear gloves and closed shoes to protect your hands and feet."]),
E("Indoor mall walking", "Easy", 30, "None", "Indoors", True, ["Walk laps of a mall or large store at a steady pace.", "Good for hot, cold or rainy days.", "Add a brisk lap every 10 minutes."], after_meal=True),
E("Pickleball", "Moderate", 45, "Paddle and ball", "Court", False, ["Warm up with gentle rallies.", "Play doubles to keep the pace friendly.", "Take water breaks between games."]),
E("Badminton", "Moderate", 45, "Racket and shuttle", "Court", False, ["Warm up with easy rallies.", "Play for fun, focusing on movement rather than winning every point.", "Rest between games."]),
E("Doubles tennis", "Moderate", 45, "Racket and balls", "Court", False, ["Warm up with groundstrokes from the baseline.", "Doubles means less running than singles.", "Drink water at every changeover."]),
E("Active housework", "Easy", 20, "None", "Home", True, ["Vacuum, mop or tidy at a brisk pace.", "Put on music and keep moving for 20 minutes.", "Counts toward your daily activity."], after_meal=True),
E("Indoor cycling class", "Vigorous", 45, "Spin bike", "Gym", True, ["Ask the instructor to set up your bike.", "Ride at your own effort, not the class's.", "Lower resistance any time you need to."]),
E("Recreational soccer", "Vigorous", 45, "Football and shoes", "Field", False, ["Warm up with jogging and passing.", "Play small-sided games with rest breaks.", "Check your feet afterward."]),
E("Basketball shootaround", "Moderate", 30, "Basketball", "Court", False, ["Shoot from different spots and chase your own rebounds.", "Add easy dribbling laps between sets.", "Rest when you need to."]),
E("Tabata bodyweight cardio", "Vigorous", 12, "None", "Home", False, ["Warm up for 4 minutes.", "Do 20 seconds hard (high knees or squat jumps) and 10 seconds rest, 8 times.", "Cool down for 4 minutes. For experienced exercisers."]),
]

STRENGTH = [
E("Chair squats", "Moderate", 10, "Sturdy chair", "Home", True, ["Stand in front of a chair, feet hip-width apart.", "Sit back slowly until you lightly touch the seat.", "Stand up by pushing through your heels.", "Do 3 sets of 10."]),
E("Sit-to-stand", "Easy", 10, "Sturdy chair", "Home", True, ["Sit near the front of the chair, feet flat.", "Lean forward and stand up without using your hands if you can.", "Sit down slowly. Do 3 sets of 8 to 10."]),
E("Wall push-ups", "Easy", 10, "Wall", "Home", True, ["Place your hands on a wall at shoulder height.", "Step back so your body is at a slight angle.", "Bend your elbows to bring your chest toward the wall, then push back.", "Do 3 sets of 10 to 12."]),
E("Incline push-ups", "Moderate", 10, "Counter or bench", "Home", True, ["Place your hands on a sturdy counter or bench.", "Keep your body in a straight line from head to heels.", "Lower your chest, then push back up. Do 3 sets of 8 to 12."]),
E("Glute bridges", "Easy", 10, "Mat", "Home", True, ["Lie on your back with knees bent and feet flat.", "Squeeze your glutes and lift your hips until your body forms a line.", "Lower slowly. Do 3 sets of 12."]),
E("Reverse lunges", "Moderate", 10, "None", "Home", True, ["Stand tall, then step one foot back and lower both knees.", "Push through the front heel to return.", "Alternate legs. Do 3 sets of 8 per leg; hold a chair for balance."], balance=True),
E("Dumbbell step-ups", "Moderate", 15, "Step and dumbbells", "Home or gym", True, ["Hold light dumbbells at your sides.", "Step up onto a low, sturdy step and stand tall.", "Step down slowly. Do 3 sets of 10 per leg."], balance=True),
E("Resistance band rows", "Easy", 10, "Resistance band", "Home", True, ["Anchor the band at chest height or loop it around your feet while seated.", "Pull the handles to your ribs, squeezing your shoulder blades.", "Return slowly. Do 3 sets of 12."]),
E("Resistance band chest press", "Easy", 10, "Resistance band", "Home", True, ["Wrap the band behind your upper back and hold one end in each hand.", "Press your hands forward until your arms are straight.", "Return slowly. Do 3 sets of 12."]),
E("Band pull-aparts", "Easy", 8, "Resistance band", "Home", True, ["Hold the band in front of you at shoulder height.", "Pull your hands apart until the band touches your chest.", "Return slowly. Do 3 sets of 15."]),
E("Seated dumbbell shoulder press", "Moderate", 10, "Dumbbells and chair", "Home or gym", True, ["Sit tall holding dumbbells at shoulder height.", "Press them overhead without arching your back.", "Lower slowly. Do 3 sets of 10."]),
E("Dumbbell biceps curls", "Easy", 8, "Dumbbells", "Home or gym", True, ["Stand with dumbbells at your sides, palms forward.", "Curl the weights up, keeping your elbows still.", "Lower slowly. Do 3 sets of 12."]),
E("Chair triceps dips", "Moderate", 8, "Sturdy chair", "Home", True, ["Sit on the edge of a chair with hands beside your hips.", "Slide forward and lower your body a few inches by bending your elbows.", "Push back up. Do 3 sets of 8 to 10. Skip if your shoulders hurt."]),
E("Dumbbell Romanian deadlift", "Moderate", 12, "Dumbbells", "Home or gym", True, ["Stand holding dumbbells in front of your thighs.", "Hinge at the hips with a flat back, sliding the weights down to your shins.", "Squeeze your glutes to stand. Do 3 sets of 10."]),
E("Goblet squat", "Moderate", 12, "One dumbbell or kettlebell", "Home or gym", True, ["Hold a weight at your chest with both hands.", "Squat down, keeping your chest up and knees over your toes.", "Stand up through your heels. Do 3 sets of 10."]),
E("Kettlebell swing", "Vigorous", 12, "Kettlebell", "Gym", False, ["Hinge at the hips and hold the kettlebell between your legs.", "Drive your hips forward to swing it to chest height.", "Let it fall back and repeat. Do 4 sets of 12. Learn the form with a coach first."]),
E("Plank", "Moderate", 8, "Mat", "Home", True, ["Rest on your forearms and toes, or on your knees to make it easier.", "Keep a straight line from head to heels or knees.", "Hold for 20 to 30 seconds, 3 times. Keep breathing."]),
E("Side plank", "Moderate", 8, "Mat", "Home", True, ["Lie on your side and prop yourself on one forearm.", "Lift your hips so your body forms a line; bend the bottom knee to make it easier.", "Hold for 15 to 30 seconds per side, 2 to 3 times."]),
E("Bird dog", "Easy", 8, "Mat", "Home", True, ["Kneel on hands and knees.", "Reach one arm forward and the opposite leg back, keeping your back flat.", "Hold for 3 seconds and switch. Do 3 sets of 8 per side."]),
E("Dead bug", "Easy", 8, "Mat", "Home", True, ["Lie on your back with arms up and knees bent at 90 degrees.", "Lower the opposite arm and leg toward the floor while keeping your lower back down.", "Return and switch. Do 3 sets of 8 per side."]),
E("Calf raises", "Easy", 8, "Wall or chair", "Home", True, ["Stand holding a wall or chair.", "Rise up onto the balls of your feet.", "Lower slowly. Do 3 sets of 15."], balance=True),
E("Wall sit", "Moderate", 8, "Wall", "Home", True, ["Lean your back against a wall and slide down until your knees are bent.", "Keep knees over ankles and stop before it hurts.", "Hold for 20 to 40 seconds, 3 times."]),
E("Full-body dumbbell circuit", "Vigorous", 25, "Dumbbells", "Home or gym", False, ["Do goblet squats, rows, shoulder presses and Romanian deadlifts, 10 reps each.", "Move from one to the next with little rest.", "Rest 90 seconds and repeat 3 times."]),
E("Resistance band full-body circuit", "Moderate", 20, "Resistance band", "Home", True, ["Do band squats, rows, chest presses and pull-aparts, 12 reps each.", "Rest 30 seconds between moves.", "Repeat the circuit 3 times."]),
E("Gym machine circuit", "Moderate", 35, "Weight machines", "Gym", True, ["Use the leg press, chest press, seated row and lat pulldown.", "Choose a weight you can lift 10 to 12 times with good form.", "Do 2 to 3 sets on each machine. Ask staff to set them up the first time."]),
E("Farmer's carry", "Moderate", 10, "Two dumbbells or shopping bags", "Home or gym", True, ["Hold a weight in each hand at your sides.", "Walk tall for 30 to 40 steps.", "Rest and repeat 4 times."]),
E("Back extension (superman)", "Easy", 8, "Mat", "Home", True, ["Lie face down with arms by your sides.", "Gently lift your chest and legs a few inches.", "Hold for 3 seconds and lower. Do 3 sets of 8."]),
E("Side-lying leg raises", "Easy", 8, "Mat", "Home", True, ["Lie on your side with legs straight.", "Lift the top leg to hip height, then lower slowly.", "Do 3 sets of 12 per side."]),
E("Chair strength circuit", "Easy", 15, "Sturdy chair", "Home", True, ["Do sit-to-stands, seated knee lifts, chair push-ups and seated band rows, 10 each.", "Rest 30 seconds between moves.", "Repeat 2 to 3 times."]),
E("Bodyweight strength circuit", "Moderate", 20, "Mat", "Home", True, ["Do squats, incline push-ups, glute bridges and a plank, 10 to 12 reps each (plank 20 seconds).", "Rest 30 seconds between moves.", "Repeat 3 times."]),
]

MIND = [
E("Gentle hatha yoga flow", "Easy", 20, "Mat", "Home", True, ["Start in easy seated breathing for 2 minutes.", "Move slowly through cat-cow, low lunge, warrior II and child's pose.", "Hold each pose for 5 breaths.", "Finish lying down for 3 minutes."]),
E("Chair yoga", "Easy", 15, "Sturdy chair", "Home", True, ["Sit tall with feet flat.", "Do seated cat-cow, side stretches, gentle twists and ankle circles.", "Breathe slowly through each move."]),
E("Sun salutations (Surya Namaskar)", "Moderate", 15, "Mat", "Home", True, ["Learn the 12-pose sequence slowly first.", "Move with your breath: inhale to lift, exhale to fold.", "Do 4 to 8 rounds at a steady pace."], head_down=True),
E("Restorative yoga", "Easy", 25, "Mat, cushions and blankets", "Home", True, ["Set up supported poses: supported child's pose, legs on a chair, reclined bound angle.", "Stay in each for 3 to 5 minutes.", "Breathe slowly and let your muscles soften."]),
E("Bedtime yoga for sleep", "Easy", 15, "Mat or bed", "Home", True, ["Dim the lights.", "Do gentle knee-to-chest, reclined twist and legs-up-the-wall.", "Finish with 2 minutes of slow breathing."]),
E("Yoga for back care", "Easy", 15, "Mat", "Home", True, ["Do cat-cow, child's pose, sphinx and knee-to-chest.", "Move slowly and stay in a pain-free range.", "Hold each pose for 5 to 8 breaths."]),
E("Balance practice", "Easy", 10, "Wall or chair", "Home", True, ["Stand next to a wall or chair.", "Practice standing on one foot for 10 seconds, heel-to-toe walking and slow weight shifts.", "Repeat 3 times. Important if you have reduced feeling in your feet."], balance=True),
E("Tai chi basics", "Easy", 20, "None", "Home or park", True, ["Stand with knees softly bent.", "Learn the opening, wave hands like clouds and single whip moves from a beginner video or class.", "Move slowly and shift your weight smoothly."], balance=True),
E("Qigong: Eight Brocades", "Easy", 15, "None", "Home or park", True, ["Stand relaxed with feet hip-width apart.", "Go through the eight standing movements slowly with your breath.", "Repeat each 6 to 8 times."]),
E("Pilates mat basics", "Moderate", 20, "Mat", "Home", True, ["Learn neutral spine and core breathing lying down.", "Do the hundred (modified), single-leg stretch, bridge and side-lying leg lifts.", "Move with control, not speed."]),
E("Beginner Pilates core", "Moderate", 15, "Mat", "Home", True, ["Lie on your back and draw your belly gently in.", "Do toe taps, dead bugs and pelvic tilts, 10 each.", "Breathe out on the effort."]),
E("Box breathing", "Easy", 5, "None", "Anywhere", True, ["Breathe in for 4 counts.", "Hold for 4, breathe out for 4, hold for 4.", "Repeat for 5 minutes."]),
E("4-7-8 breathing", "Easy", 5, "None", "Anywhere", True, ["Breathe in through your nose for 4 counts.", "Hold for 7 counts.", "Breathe out through your mouth for 8 counts. Repeat 4 times; useful before bed."]),
E("Alternate nostril breathing (Nadi Shodhana)", "Easy", 8, "None", "Home", True, ["Sit comfortably and close your right nostril with your thumb.", "Breathe in through the left, close it, and breathe out through the right.", "Breathe in through the right, switch, and breathe out through the left. Continue for 5 to 8 minutes."]),
E("Belly breathing", "Easy", 5, "None", "Anywhere", True, ["Place one hand on your chest and one on your belly.", "Breathe in slowly so only the belly hand rises.", "Breathe out slowly. Continue for 5 minutes."]),
E("Body scan meditation", "Easy", 10, "None", "Home", True, ["Lie or sit comfortably and close your eyes.", "Move your attention slowly from your toes to your head.", "Notice each area without judging it."]),
E("Mindful walking", "Easy", 15, "None", "Outdoors", True, ["Walk slowly and notice each step.", "Pay attention to sounds, smells and the feeling of your feet.", "When your mind wanders, gently return to your steps."], after_meal=True),
E("Progressive muscle relaxation", "Easy", 15, "None", "Home", True, ["Tense one muscle group for 5 seconds, starting with your feet.", "Release and notice the difference for 10 seconds.", "Work up through your body to your face."]),
E("Mindful eating practice", "Easy", 10, "A meal", "Anywhere", True, ["Put your phone away and sit down to eat.", "Take small bites, put the fork down between bites and chew slowly.", "Notice when you start to feel satisfied."]),
E("Full-body stretch", "Easy", 12, "Mat", "Home", True, ["Stretch calves, hamstrings, quads, hips, chest and shoulders.", "Hold each stretch for 20 to 30 seconds without bouncing.", "Breathe slowly throughout."]),
E("Desk stretches", "Easy", 5, "Chair", "Office", True, ["Do neck tilts, shoulder rolls, seated twists and wrist stretches.", "Stand and do a calf stretch against the desk.", "Repeat every couple of hours."]),
E("Hip and hamstring mobility", "Easy", 10, "Mat", "Home", True, ["Do lying hamstring stretches with a strap, figure-4 stretches and low lunges.", "Hold each for 30 seconds per side.", "Stay in a comfortable range."]),
E("Neck and shoulder release", "Easy", 8, "None", "Anywhere", True, ["Roll your shoulders back 10 times.", "Tilt your ear toward each shoulder and hold for 20 seconds.", "Clasp your hands behind your back and open your chest."]),
E("Foam rolling", "Easy", 10, "Foam roller", "Home or gym", True, ["Roll slowly over calves, thighs, glutes and upper back.", "Pause on tight spots for 20 seconds.", "Avoid rolling directly on joints or your lower back."]),
E("Vinyasa flow", "Moderate", 30, "Mat", "Home or studio", True, ["Warm up with breathing and cat-cow.", "Link sun salutations with standing poses, moving with each breath.", "Finish with seated stretches and rest."], head_down=True),
E("Power yoga", "Vigorous", 30, "Mat", "Studio", False, ["Take a class or follow an intermediate video.", "Expect strong standing poses, holds and faster flows.", "Rest in child's pose whenever you need to."], head_down=True),
E("Humming bee breath (Bhramari)", "Easy", 5, "None", "Home", True, ["Sit tall and close your eyes.", "Breathe in, then hum softly as you breathe out.", "Repeat 6 to 10 times and notice the calm."]),
E("Loving-kindness meditation", "Easy", 10, "None", "Home", True, ["Sit comfortably and breathe slowly.", "Silently repeat kind wishes for yourself, then someone you love, then others.", "Return to the phrases when your mind wanders."]),
E("Evening wind-down routine", "Easy", 15, "None", "Home", True, ["Turn off screens 30 minutes before bed.", "Do 5 minutes of gentle stretches and 5 minutes of slow breathing.", "Write down one thing that went well today."]),
E("Yoga nidra", "Easy", 20, "Mat or bed", "Home", True, ["Lie down comfortably and follow a guided yoga nidra recording.", "Stay still and let your attention move where it's guided.", "It's fine if you fall asleep."]),
]

BASE_TIP = "If you use insulin or a sulfonylurea such as glipizide, check your glucose before you start and carry fast-acting carbs. Ask your care team what level is safe for you to begin."

def tips(ex, cat):
    t = []
    if cat != "Mind-body" or ex["intensity"] != "Easy":
        t.append(BASE_TIP)
    if ex["intensity"] == "Vigorous":
        t.append("Check with your doctor before vigorous exercise if you have heart disease, eye disease (retinopathy) or uncontrolled blood pressure.")
    if cat == "Strength":
        t.append("Breathe out as you lift and don't hold your breath, which raises blood pressure.")
    if cat == "Cardio" and ex["setting"] not in ("Pool",):
        t.append("Wear well-fitting shoes and check your feet afterward, especially if you have reduced feeling in them.")
    if ex["balance"]:
        t.append("Keep a wall or chair within reach for balance.")
    if ex["head_down"]:
        t.append("If you have retinopathy or high blood pressure, skip head-below-heart poses such as forward folds and downward dog.")
    if ex["after_meal"]:
        t.append("Good after meals: 10 to 15 minutes within an hour of eating can lower the glucose rise.")
    return t

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

out, problems = [], []
for cat, lst in (("Cardio", CARDIO), ("Strength", STRENGTH), ("Mind-body", MIND)):
    for ex in lst:
        if ex["intensity"] not in ("Easy", "Moderate", "Vigorous"): problems.append(f"{ex['name']}: bad intensity")
        if not (2 <= len(ex["steps"]) <= 5): problems.append(f"{ex['name']}: {len(ex['steps'])} steps")
        out.append({"id": slug(ex["name"]), "name": ex["name"], "category": cat, "intensity": ex["intensity"], "minutes": ex["minutes"],
                    "equipment": ex["equipment"], "setting": ex["setting"], "low_impact": ex["low_impact"], "after_meal": ex["after_meal"],
                    "no_equipment": ex["equipment"] in ("None",), "steps": ex["steps"], "safety": tips(ex, cat)})

counts = Counter(x["category"] for x in out)
if counts != {"Cardio": 40, "Strength": 30, "Mind-body": 30}: problems.append(f"counts {dict(counts)}")
dups = [k for k, v in Counter(x["id"] for x in out).items() if v > 1]
if dups: problems.append(f"duplicate ids {dups}")
print(len(out), "exercises", dict(counts), "| intensity", dict(Counter(x["intensity"] for x in out)),
      "| low impact", sum(x["low_impact"] for x in out), "| after meals", sum(x["after_meal"] for x in out), "| no equipment", sum(x["no_equipment"] for x in out))
if problems: print("PROBLEMS:", *problems, sep="\n"); sys.exit(1)

json.dump(out, open("exercises.json", "w"), ensure_ascii=False, indent=1)
with open("exercises.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "category", "intensity", "minutes", "equipment", "setting", "low_impact", "after_meal", "steps", "safety"])
    for x in out:
        w.writerow([x["id"], x["name"], x["category"], x["intensity"], x["minutes"], x["equipment"], x["setting"], x["low_impact"], x["after_meal"], " | ".join(x["steps"]), " | ".join(x["safety"])])
print("wrote exercises.json and exercises.csv")
