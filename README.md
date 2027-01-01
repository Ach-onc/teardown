# Teardown

Computers, a human, a flower, a virus and a whole bacterium, all to take apart in your browser and zoom into until you see atoms.

**[Try it in your browser](https://teardown-site-iota.vercel.app)**

<img src="media/opening.webp" width="100%" alt="A walking robot comes apart piece by piece and goes back together">

| | |
|---|---|
| ![iPhone coming apart](media/iphone-12.webp) | ![Graphics card coming apart](media/graphics-card.webp) |
| ![Human coming apart in layers](media/human.webp) | ![Game console coming apart](media/game-console.webp) |
| ![Virus coming apart](media/phage.webp) | ![Hard drive coming apart](media/hard-drive.webp) |

From the main board of a phone down to the atoms in its chip:

![Zooming into a phone's processor, through its wiring, down to single atoms](media/dive.webp)

Some of the others:

![Sixteen of the devices and living things](media/wall.jpg)

The 3D models are made by people who share them under free licences. Each one is credited on the page.
No AI makes the models. The short part descriptions were written with an AI's help. Each piece was looked at, but only a few were checked against repair guides.

Eight devices are special: the data centre server, laptop, AR headset, game console, bitcoin miner, walking robot, robot arm and mouse. Their makers
publish the real factory files, so the scripts in `assemble/` put them together from those. Every part sits where its own screw holes say,
and `pcb.py` paints the circuit boards from their drawings, track by track. The put together models are shared under the same licences as
the files. Logos are left out.

What the files don't say is a guess or a standard size:
- walking robot: the copper wire on the motors, the tracks on the red main board, the writing on the chips
- server: the hard drives, fans, cables, the inside of the power supply, the thin copper lines and the tiny parts on the board
- AR headset: the pictures on the displays and the inside of the hand tracker
- bitcoin miner: the fan, its cable, the brass legs, the words on the display. The chip's shape is its older brother's, resized
- the rest: the pictures on the screens, the tracks on the robot arm's small boards, the mouse's feet and screws, the look of the batteries

Four are alive, or nearly. They are put together by scripts in `assemble/` too, from what scientists measured:
- human: 198 pieces from a medical atlas, sorted into layers. It has no skin, and it is not complete: hair and sex organs are left out, and so are most nerves
  and small vessels. The colours are made up, and so is the fine pattern on every surface
- virus: every atom of its shell and tail was measured. The skin around them is made here. The middle of the long legs was never measured, so that is a plain rod,
  and how the DNA is wound up inside is a guess, but it has the real length
- bacterium: a published model of a whole Mycoplasma cell, with 28,243 proteins. Nobody can photograph that yet: the scientists worked out how many
  of each there are and packed them in. Colours are made up, and the cell's skin is drawn smooth
- lily: a real flower, photographed from all sides. The cuts between the parts are made here, along the creases

| Device | 3D model | Author | Licence |
|---|---|---|---|
| Human | [BodyParts3D 3.0](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/desc.html) | BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International | CC BY 4.0 |
| Virus | Protein Data Bank [9MKB](https://www.rcsb.org/structure/9MKB), [7VS5](https://www.rcsb.org/structure/7VS5), [4UXE](https://www.rcsb.org/structure/4UXE), [2XGF](https://www.rcsb.org/structure/2XGF) | Fokine, Rao and others | CC0 |
| Bacterium | [Mycoplasma genitalium model](https://github.com/ccsb-scripps/MycoplasmaGenitalium) | Maritan, Autin, Karr, Covert, Olson and Goodsell, [2022](https://doi.org/10.1016/j.jmb.2021.167351) | MIT (`src/mesoscope-licence.txt`) |
| Lily | [Siberian lily](https://sketchfab.com/3d-models/none-cb851e66c8674117b8c9ee13da686584) | ffish.asia and floraZia.com | CC0 |
| Data centre server | [Open Compute Project server v1](https://github.com/facebookarchive/opencompute) | Open Compute Project | CC BY 3.0 |
| AR headset | [Project North Star, factory files](https://github.com/leapmotion/ProjectNorthStar) | Leap Motion | Apache 2.0 |
| Laptop | [MNT Reform, factory files](https://source.mnt.re/reform/reform) | MNT Research | CERN-OHL-S 2.0 |
| Game console | [F1GameStation, factory files](https://github.com/kami4ka/F1GameStation-Handheld) | kami4ka | CERN-OHL-S 2.0 |
| Water-cooled PC | [Custom Desk with Buit-in Computer - DIY](https://sketchfab.com/3d-models/none-9f38227c33a2440eb80e89b1cae9c955) | rossrobotics | CC BY 4.0 |
| Bitcoin miner | [Bitaxe Gamma, factory files](https://github.com/bitaxeorg/bitaxeGamma) | Bitaxe community | CERN-OHL-S 2.0 |
| Walking robot | [Bolt, a six motor walking robot, factory file](https://github.com/open-dynamic-robot-initiative/open_robot_actuator_hardware) | Open Dynamic Robot Initiative | BSD 3-Clause |
| Robot arm | [SO-101 robot arm, factory file](https://github.com/TheRobotStudio/SO-ARM100) | The Robot Studio | Apache 2.0 |
| iPhone 12 | [iPhone 12](https://sketchfab.com/3d-models/iphone-12-teardown-708eaa5d195544918e5f70b69eedcdfa) | Peter_D | CC BY 4.0 |
| Motherboard | [Rog Strix x370-f Motherboard](https://sketchfab.com/3d-models/none-56bd8923fdf341fd8d81b717055a61dd) | MUSHROOM_BUILDS | CC BY 4.0 |
| Gaming PC | [Custom Gaming PC](https://sketchfab.com/3d-models/none-1a24273417534f69afa0f7c62b643ffc) | Yolala3D / Y3D | CC BY 4.0 |
| Mini data centre | [Skyminer 2.0](https://sketchfab.com/3d-models/none-6d1ecf8d37774da5898463f5ec0f2b5d) | Vadim Fedenko | CC BY 4.0 |
| Processor | [Processor Intel Core i9](https://sketchfab.com/3d-models/none-cdfe2dfc7b884f25964ada8b11dc535b) | Ivan Vakulko | CC BY 4.0 |
| Mouse | [Ploopy Mouse, factory files](https://github.com/ploopyco/mouse) | Ploopy | CERN-OHL-S 2.0 |
| Graphics card | [GeForce RTX 3080 Graphics Card](https://sketchfab.com/3d-models/none-8b947ee1bf7a4e3d8ffa1c24893ac160) | _surovic_ | CC BY 4.0 |
| Twin graphics card | [Placa de video - GTX 690](https://sketchfab.com/3d-models/none-66f275db55764a8785e9735ebe684a07) | Sin Red | CC BY 4.0 |
| 3D card | [VideoCard 3Dfx Voodoo Graphics](https://sketchfab.com/3d-models/none-809264c79923462a82dbc8ec70fe1624) | Хлюпич | CC BY 4.0 |
| Raspberry Pi | [Raspberry Pi 4 Compute Module (CM4)](https://sketchfab.com/3d-models/none-272a7060c84a430ba494b325f56d80f1) | Vacui | CC BY 4.0 |
| Laptop fan | [Laptop cooling fan](https://sketchfab.com/3d-models/none-0796a914f76944f8bb443dce83dc0c8a) | Guy in a Poncho | CC BY 4.0 |
| Resin printer | [Resin 3D Printer](https://sketchfab.com/3d-models/none-b77b9c1c4c1b4a35a867beebeac5de60) | YouniqueĪdeaStudio | CC BY 4.0 |
| Mini PC | [ASROCK Industrial Motherboard 4X4-V1000M-02](https://sketchfab.com/3d-models/none-8f59d4a8e2fe43d292f5fc0e3ed2c2bc) | Joachim.Bornemann | CC BY 4.0 |
| Humanoid robot | [HR-OS1 Humanoid Robot Kit - Endo v1.0](https://sketchfab.com/3d-models/none-28d2a6f8729d4d508820bcfd8f943bab) | Interbotix | CC BY-SA 4.0 |
| Rover | [Leo Rover](https://sketchfab.com/3d-models/none-3cfcacdab95345da843ad57d0b74b009) | Leo Rover | CC BY 4.0 |
| Control cabinet | [Automation Panel Sample](https://sketchfab.com/3d-models/none-bee84d14ec3f43bc89645d4ba7c533d4) | Denis Silva | CC BY 4.0 |
| Servo motor | [Servo](https://sketchfab.com/3d-models/none-8399c04109964c2a89f9fee859adb115) | oparaskos | CC BY 4.0 |
| Wi-Fi robot | [ESP32 WiFi Robot](https://sketchfab.com/3d-models/none-130dad6fa992467e808a5deb2a53d82f) | Max.K | CC BY 4.0 |
| FPV robot | [Zerobot Pro - Raspberry FPV Robot](https://sketchfab.com/3d-models/none-4c625d1aff004e889357951b01326083) | Max.K | CC BY 4.0 |
| Drone | [Drone (UAV For 3D Printing)](https://sketchfab.com/3d-models/none-5a023c2f413445cbb255b6885b3998c3) | T-FLEX CAD ST (Free) | CC BY 4.0 |
| Camera | [Raspberry Pi cam v2.1](https://sketchfab.com/3d-models/none-1bbd00ae9d334f52b1b8e5f11063f63c) | F2A | CC BY 4.0 |
| SSD | [SSD Solid-State Drive](https://sketchfab.com/3d-models/none-ad215e54c381456895e21db5062f8714) | isnainul | CC BY 4.0 |
| Hard drive | [HDD](https://sketchfab.com/3d-models/none-66abd679b8934298ba8af35db56d8106) | Nadya Sarieva | CC BY 4.0 |
| Morse radio | [QCX CW transceiver](https://sketchfab.com/3d-models/none-247cf7adfb2043a39003d56a0f7cba3c) | diygoodies | CC BY 4.0 |
| Keyboard | [NZXT miniTKL - mechanical Keyboard](https://sketchfab.com/3d-models/none-bcc7172169ac49e7bb7921de405e7a4c) | BlackCube | CC BY 4.0 |
| Battery pack | [Battery 2P3S 18650](https://sketchfab.com/3d-models/none-8da91806d89b4510aea52c28d402f359) | diygoodies | CC BY 4.0 |
| Music player | [DIY Retro Audio Player](https://sketchfab.com/3d-models/none-e600978761b144e380f5e9d8b943befa) | Max.K | CC BY 4.0 |
| Wrist computer | [Vintage Clock (Blender+KiCad)](https://sketchfab.com/3d-models/none-bdd5fcb2f7fb496a8fc46b289cfee24d) | Marcin.Kwiatkowski | CC BY 4.0 |
| Satellite computer | [PyCubed Mainboardv05](https://sketchfab.com/3d-models/none-5bcdb43cd8fa4c3ba0ff12f5ae45a838) | maholli | CC BY 4.0 |
| Home computer | [ZX Spectrum 48K](https://sketchfab.com/3d-models/none-a657d72420c44e0b8402179e6d061182) | MaaB | CC BY 4.0 |
| Apollo computer | [Project Colossus - Apollo Guidance Computer](https://sketchfab.com/3d-models/none-17dd8ff638da4b18b607d2a6184f2a69) | billybobcorncob | CC BY 4.0 |
| Core memory | [Magnetic-core memory 144Bit (USSR)](https://sketchfab.com/3d-models/none-b1fa28e5cfb14a9985ee592fc59ce443) | Хлюпич | CC BY 4.0 |
| Analytical Engine | [Babbage's Analytical Engine](https://sketchfab.com/3d-models/none-6eac332409ea4e9097112f69a9915d03) | Paolo Mercogliano | CC BY 4.0 |

Changes made to them: models that were one solid lump are cut into their real parts, blocky curves are rounder, some surfaces and colours are new, lighting is new, and so is the take-apart (except the iPhone's, whose author animated it). Where a chip lifts off a board that had a picture of that chip on it, solder pads are painted underneath.

The page opens on a wall of tiles, one for each thing. Scroll to take the robot at the top apart, move the mouse across a tile to do the same to that device, and click it to go in. **Parts** at the top lists what is inside.

Use the bar to take the model apart: the camera always pulls back so everything fits. Drag to turn it, and scroll to zoom in on whatever the cursor points at. Click a part to outline it and look around it. Click it again to see it on its own. Esc goes back.

## Go inside the chip
On the iPhone, press **Go inside the chip**. It opens the phone, flies to the processor and keeps going until you can count
atoms. Scroll to take over, drag to look around, Esc to leave.

- **True to size:** the chip (88 mm², 11.8 billion transistors), the distance between gates (about 51 nm) and between fins and the
  finest wires (28 nm), and the silicon crystal, where every atom is in its real place.
- **Made up:** Apple keeps its layout secret, so where each block sits, the exact wires and the small parts around the chip are a
  typical chip, not this one. Sizes of the upper wiring layers are typical figures. Layers fade as you reach them so you can
  fall through. In a real chip the gaps between the wires are filled with glass.

## Zoom in anywhere
On every device, keep scrolling past the normal limit. The spot under the cursor keeps growing until you see atoms. There are
about fifty materials: the magnetic bits on a hard disk, the towers in a flash chip, the wires and switches of a processor,
colour filters on a camera sensor, solder, ferrite, glass, plastic, and in the living ones muscle, bone, blood, nerve cells, petals and pollen. Move the mouse and scroll to aim at another spot.
Scroll back out, or press Esc, to return. On the iPhone's processor it leads into the chip above.

- **Real:** sizes follow measured ones where they are known, such as screen dots 55 µm apart, holes in the aluminium's skin about
  100 nm apart, and metal atoms and graphite sheets at their true distances. The size of each device is its real size, or a good guess.
- **Real atoms:** the protein, cell skin and DNA at the very end are not typical balls, they are cut out of the measured virus and the bacterium model.
- **Made up:** the exact scratches, grains, lumps, cells and bits. It shows what that kind of material typically looks like, not a scan of
  this one. Colours stop meaning anything below about 400 nm, so it turns grey there like an electron microscope picture.

## How it fits together
| File | Job |
|---|---|
| `library/*.json` | one card per model: author, licence, size, part names, what each part does, how it is cut, how it comes apart, which material is where |
| `src/real.js` | loads a model and splits it into parts |
| `src/apart.js` | takes a model apart in layers, one piece after another |
| `src/finish.js` | realistic plastic, metal, rubber and lacquer for models that came with plain colours |
| `src/view.js` | film lights with a visible beam, backdrop, lens blur, soft shadows (started from One of one) |
| `src/dive.js` | the dive into the iPhone's chip: board, chip, wiring, switches and atoms, all built to scale, and the timeline that runs it |
| `src/grain.js` | zoom in anywhere: one formula per material for its surface, and its atoms |
| `src/alive.js`, `src/measured.js` | the same for living things, and their real atoms (made by `assemble/atoms.py`) |
| `src/flesh.js` | how muscle, bone, organs, molecules and petals look from normal distance |
| `src/chipface.js`, `src/faceworker.js` | draws the face of the chip, in the background |
| `src/home.js` | the front page: the opening, the wall of tiles and the filters. It only shows photos, so the graphics card rests until you open a device |
| `src/main.js`, `src/index.html`, `src/site.css` | the page with one device, and the looks of everything |
| `src/word.json`, `word.py` | the shapes of the big stretching title, and the script that made them |
| `prepare.py`, `src/prepare.js`, `src/smooth.js` | run once per new model: cuts it into real parts, rounds off blocky curves and saves `smooth.glb` next to the original |
| `build.py` | puts it all in `dist/` |
| `posters.py` | photographs every device in the real app for the front page. Run it after `build.py` when a device or the lighting changed, it only redoes what is out of date |
| `media.py` | makes the pictures and animations in this README. Run it after `posters.py` |
| `tests/site.py` | uses the front page like a person: opening, tiles, filters, in and out of devices, small windows |
| `tests/names.py` | checks on pictures that no name sits on top of its device |
| `tests/use.py` | uses the page of a device like a person |
| `tests/parts.py` | clicks every part of every model |
| `tests/dive.py` | plays the dive, jumps around in it, turns into every corner and leaves again |
| `tests/deep.py` | scrolls into the materials down to atoms, looks around and comes back out |
| `tests/atoms.py` | goes into every material on every model, down to atoms and back |
| `tests/zoom.py` | zooms at the cursor and checks that everything always fits |

The model files are not in git. `build.py` looks for them in `../downloads/teardown-models/<name>/model.glb`.
The font is a trimmed copy of [Hubot Sans](https://github.com/github/hubot-sans) by GitHub, renamed as its licence asks, under the SIL Open Font License (`src/font-licence.txt`).
On Windows, `Open teardown.bat` opens the page on the faster graphics card.

`research.py`, `fix.py`, `label.py`, `src/build.js`, `src/kit.js`, `src/casing.js` and `models/` belong to the first version, where an AI designed the models. The page no longer uses them. Cards in `library/off/` are finished but not shown.
