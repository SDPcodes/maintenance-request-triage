"""Generate the synthetic maintenance-request dataset.

Train and test use different problem descriptions, so the test score measures
wording the model has not seen. No real tenant data is used.
"""
import csv
import random
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

TRAIN = {
"electrical": """the socket behind the sofa is sparking when I plug anything in
there is a burning smell coming from the light switch
the bedroom lights keep flickering on and off
the breaker trips every time I turn on the kettle
half of the sockets in the living room have no power
the ceiling light buzzes and then goes dark
I got a small shock from the wall switch
the fuse box is making a crackling noise
the power went out in the kitchen only
wires are hanging out of the light fitting in the hallway
the plug outlet near the desk is hot to touch
the main switch keeps tripping at night
the outlet has scorch marks around it
the bathroom light does not turn on even with a new bulb
smoke came out of the socket next to the bed
the doorbell wiring is exposed and buzzing
the circuit breaker will not reset
the wall outlet cracked and I can see live wires
the lights dim whenever another switch is used
electric shock from the metal cover of the switch
no electricity in the second bedroom since morning
the switch in the corridor sparks when pressed
the electrical panel smells like burning plastic
the balcony light has a short circuit after the rain
the sockets in the study stopped working after a loud pop
the light switch feels warm and makes a humming sound
the voltage seems to jump and bulbs keep blowing
the extension point in the wall is loose and sparking
power keeps cutting out in the living room
the ceiling fan switch gives a tingle when touched""",
"plumbing": """the kitchen tap will not stop dripping
water is leaking under the bathroom sink
the toilet does not flush properly
the shower drain is blocked and water is backing up
there is no hot water in the shower
the pipe under the kitchen sink has burst
the toilet keeps running all night
the water pressure is very low in the bathroom
the sink is clogged and smells bad
water is dripping from the ceiling below the upstairs bathroom
the toilet bowl is overflowing onto the floor
the shower head leaks even when turned off
brown water is coming from the taps
the drain in the balcony is blocked and flooding
the bathroom tap handle came off and water sprays out
the water heater pipe is leaking onto the floor
the kitchen drain gurgles and empties slowly
there is a damp patch growing where the pipes run
the flush button is stuck
no water is coming out of any tap
the bathtub does not drain
the pipe joint behind the toilet is leaking
the sewage smell from the drain is terrible
the stop valve is jammed and I cannot turn off the water
the basin is cracked and leaks on the floor
the water tank overflow is running down the wall
the bidet hose has split and is spraying water
hot tap runs cold after a minute
the floor of the shower floods every morning
water is seeping from the pipe in the wall""",
"appliance": """the fridge is not cooling and food is spoiling
the washing machine stops in the middle of a cycle
the oven does not heat up
the dishwasher leaves everything dirty
the microwave turns on but does not heat food
the air conditioner blows warm air
the freezer is covered in thick ice
the washing machine shakes and bangs during the spin
the cooker hood fan is not working
the dryer runs but clothes stay wet
the fridge makes a loud rattling noise
one burner on the stove does not ignite
the air conditioning remote does nothing and the unit stays off
the dishwasher door will not close
the oven door hinge is broken
the washing machine drum does not turn
the fridge door seal is torn
the tumble dryer shows an error code
the freezer stopped freezing
the hob knobs are broken and the stove cannot be used
the air conditioner is making a grinding sound
the microwave plate does not spin
the dishwasher does not start a programme
the washing machine display shows an error and it is locked
the oven temperature is wrong and burns every meal
the fridge light works but it is warm inside
the air conditioner unit rattles all night
the dryer takes three hours for one load
the kettle supplied with the flat stopped working
the extractor fan above the cooker is very loud""",
"general": """the front door lock is stiff and hard to turn
the bedroom window does not close
paint is peeling off the living room wall
a tile in the hallway is cracked
the wardrobe door fell off its hinge
there are ants all over the kitchen counter
the lift is very slow and stops at every floor
the balcony railing is loose
the curtain rail came down from the wall
the front gate does not close by itself
there is mould on the bedroom wall
the door handle came off in my hand
I lost my mailbox key and need a new one
the carpet in the corridor is torn
the window glass has a crack
rubbish has not been collected from the bin room
the kitchen cabinet shelf has collapsed
the neighbours upstairs are noisy and the floor creaks
the wooden floor board is lifting
I saw mice near the store room
the bathroom door does not lock
the parking space line paint has worn away
the mosquito net on the window is ripped
the stair handrail is wobbly
the main entrance door closer is broken
there are cockroaches in the store cupboard
the bedroom door scrapes along the floor
the drawer in the kitchen unit is stuck
the wall plaster is crumbling near the entrance
the intercom panel cover is missing a screw""",
}
# Extra training variety: every component is paired with a sample of the faults it can have.
PARTS = {
"electrical": (
    ["wall socket", "power outlet", "plug point", "light switch", "circuit breaker", "fuse box", "ceiling light",
     "wiring", "electrical panel", "light fitting", "main switch", "power supply", "lamp holder", "lights"],
    ["is sparking", "smells like burning", "has no power", "keeps tripping", "is buzzing", "gave me a shock",
     "is flickering", "went off with a pop", "is hot and discoloured", "has exposed live wires", "is smoking",
     "cuts out at random", "turned black", "is dead after the storm"]),
"plumbing": (
    ["kitchen tap", "bathroom sink", "toilet", "shower", "drain", "water pipe", "basin", "cistern", "hot water supply",
     "bathtub", "waste pipe", "faucet", "flush tank", "sewer line"],
    ["is leaking", "is blocked", "keeps dripping", "is overflowing", "has burst", "has low pressure", "is backing up",
     "will not drain", "will not flush", "only runs cold", "smells of sewage", "is flooding the floor",
     "cannot be shut off", "is spraying water"]),
"appliance": (
    ["fridge", "refrigerator", "washing machine", "oven", "dishwasher", "dryer", "air conditioner", "freezer",
     "microwave", "stove", "cooker", "cooker hood", "hob", "AC unit"],
    ["is not cooling", "does not heat", "stops mid cycle", "makes a loud noise", "will not start", "shows an error code",
     "is not spinning", "is broken", "has a broken door", "runs all the time", "does not turn on", "vibrates badly",
     "takes too long", "stopped working"]),
"general": (
    ["front door", "door lock", "window", "wall paint", "floor tile", "cupboard", "wardrobe", "balcony railing",
     "stair handrail", "gate", "carpet", "ceiling plaster", "door handle", "curtain rail"],
    ["is loose", "is jammed", "is cracked", "will not close", "will not open", "came off", "is peeling", "is damaged",
     "has a hole in it", "is wobbly", "is worn out", "needs replacing", "is covered in mould", "is infested with insects"]),
}
TEST = {
"electrical": """sparks flew out when I used the outlet in the hallway
I can smell burning near the fuse box
the lights went off and the breaker will not stay on
the switch by the door gives me a shock
the socket in the kitchen is black and smells of smoke
the living room light flickers all evening
there is bare wire showing at the ceiling light
none of the plug points in my bedroom work
the breaker trips when it rains
a wall socket is buzzing loudly
there was a pop and then no power in the study
the switch plate is hot""",
"plumbing": """the tap in the bathroom drips all day
there is a leak from the pipe below the basin
the toilet is blocked and will not flush
the shower only gives cold water
the kitchen sink is not draining
water is pouring from a burst pipe
the drain smells and backs up into the shower
hardly any water comes from the kitchen tap
the toilet leaks at the base when flushed
water is coming through the bathroom ceiling
the shower tap cannot be turned off
the balcony drain overflowed after the storm""",
"appliance": """the refrigerator is warm and the milk went bad
the washing machine will not drain or spin
the oven takes forever to heat
the air conditioner is not cooling the room
the dishwasher stops halfway
the dryer does not heat
the microwave is dead
the stove burner will not light
the freezer is leaking melted ice on the floor
the washing machine makes a grinding noise
the cooker hood does not pull any smoke
the fridge is too noisy to sleep""",
"general": """the lock on my front door is jammed
the window in the lounge will not open
there is a hole in the wall plaster
floor tiles are loose near the entrance
the cupboard door is broken
there are cockroaches in the kitchen
mould is spreading on the bedroom ceiling
the stair railing is loose
I need a replacement key for the main gate
the carpet is coming up at the edge
the bedroom door will not close
the paint in the corridor is flaking""",
}
OPEN = ["", "Hello, ", "Hi team, ", "Please help, ", "Good morning, ", "Urgent: ", "Just reporting that "]
CLOSE = ["", ". Can someone take a look?", ". It started yesterday.", ". Please send someone soon.",
         ". This is the second time this month.", ". I am home after 5pm.", ". Thank you."]


def with_parts(rng, faults_per_part=6):
    """Combine the written sentences with the component/fault pairs."""
    return {label: "\n".join([TRAIN[label]] + [f"the {part} {fault}" for part in parts
                                               for fault in rng.sample(faults, faults_per_part)])
            for label, (parts, faults) in PARTS.items()}


def rows(source, copies, rng):
    out = []
    for label, block in source.items():
        for issue in block.splitlines():
            for opening, closing in zip(rng.sample(OPEN, copies), rng.sample(CLOSE, copies)):
                out.append((opening + issue + closing, label))
    rng.shuffle(out)
    return out


def write(name, data):
    with (DATA / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["text", "label"])
        writer.writerows(data)
    print(f"{name}: {len(data)} rows")


def main():
    rng = random.Random(42)
    train = rows(with_parts(rng), 2, rng)
    write("train.csv", train)
    write("test.csv", rows(TEST, 2, rng))
    # Labelling mistake used to prove the gate works: most electrical faults are filed as general.
    write("train_mislabelled.csv", [
        (text, "general" if label == "electrical" and rng.random() < 0.8 else label) for text, label in train])


if __name__ == "__main__":
    main()
