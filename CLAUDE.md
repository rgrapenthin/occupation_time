# Occupation Time: notes for whoever changes it next

`index.html` is the game and the main version. There is no build step: edit it, open it in a browser, commit.
It loads two kinds of local file, `three.min.js` (r160) and the Barlow fonts, and nothing from other servers.
Keep the credits comment at the top and `THIRD_PARTY_LICENSES.txt`; VMOD, three.js and Barlow require their notices.

## How the file is organized

CSS and HTML first, then one script. Section comments in the script (`// ---------- hazards ----------` and so on) mark the parts.

- `WORLDS`: data for the three volcanoes: stations, permanent stations, bears, times, messages. Most text changes start here.
- `boot(WID)`: builds one volcano and runs it. Choosing another volcano stops it and boots again. `CONE`, `CAL` and `ICE` tell the worlds apart.
- `raw`, `rawW`, `H(x,z)`: terrain shape and height. The island comes from a fixed random seed, so everyone walks the same ground. `SHORE` holds the coastlines.
- `SM`: the source model of the current world: `tr(p)` the true source, `disp` surface motion, `invert` the office's fit.
- `STEPS`: the six setup steps. Each has `init`, `up` (per frame), `draw`, pointer and key handlers.
- `G`: the state of the current trip. `G.t` is the clock, `G.T` the eruption time, `G.ob` the stations on air, `G.E` the model error from 0 to 1.
- `brief()`: the observatory radio call. `finish()`: the report.

Touch: `TOUCH` is true on phones and tablets. `TT` maps each keyboard phrase to its touch wording, so **a changed message that names a key needs its `TT` entry changed too**. The touch versions of the levelling and cabling steps are in the `if(TOUCH)` block after `STEPS`. Mouse and keyboard have their own path.

## Scale

One game unit is 10 m in every number the player sees: map, markers, altitude, source models. The clock runs ten times fast, so speeds in m/s need no conversion. People, bears, the helicopter and the instruments are drawn life-size, at 1 m per unit, so nothing close to the player should show a distance.

North is -z. Azimuths are true. The needle on the antenna compass allows for a declination of 9° E.

## Geodesy

- Half-space with shear modulus 4 GPa and Poisson's ratio 0.25.
- Two or three stations: point source (Mogi, 1958). The caldera switches to the dike at three.
- Tumult Peak and Farewell Dome, from four stations: dipping prolate spheroid (Yang et al., 1988), adapted from VMOD.
- Kettle Caldera, from three stations: vertical opening dike (Okada, 1985), checked against VMOD. Its length, height and dip are fixed; the fit solves for position (2), strike, depth and opening.
- The source grows and shallows through the trip, so signals speed up toward the eruption.
- Bad setups go straight into the data: a misread height shifts the vertical, poor centering the horizontals. A poor model makes the forecast late, the eruption larger and a pyroclastic flow possible.

Choices that look like bugs but are not:

- The forecast starts late and vague and closes in on the true time as stations come on air. The printed range must always contain the true time.
- The radio call names the station closest to the modelled source. For the dike it names the one with the fastest *horizontal* motion instead: that peaks on the shoulders, and a station beside the trace barely moves.
- A station that has only just come online cannot show a trend, so the call uses the next best one and says so.
- The volcano erupts seconds after takeoff even with time on the clock, and the radio call and report say so.
- The radio call and the report share three grades of model: good (error below 0.15), usable (below 0.4), rough.
- The receiver case is open only while someone is working in it.

## Checks

    pip install playwright numpy scipy && playwright install chromium
    python3 tests/run.py

`tests/run.py` plays the game in headless Chromium through `window.game`; `python3 tests/run.py --help` lists the tests. Run `forecast` after touching the models or the clock, `ridge` after touching balance, `touch` after touching the setup steps or layout, and `trips` before a release. `vmod` needs a clone of https://github.com/uafgeotools/vmod.

The tests cannot judge sound, frame rate or how a control feels under a thumb. Try those on a laptop and a real phone.
