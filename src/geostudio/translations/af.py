"""Afrikaans, using the terms of the CAPS mathematics papers.

EXACT maps an English text to its translation. PATTERNS holds texts that contain names or
numbers: the English side is a regular expression and the Afrikaans side a template that is
filled with the matched groups. Anything missing here is shown in English.
"""

EXACT: dict[str, str] = {
    # Menus and the toolbar
    "File": "Lêer",
    "&File": "&Lêer",
    "View": "Beeld",
    "&View": "&Beeld",
    "Help": "Hulp",
    "&Help": "&Hulp",
    "Quit": "Sluit af",
    "&Quit": "&Sluit af",
    "New": "Nuut",
    "New (Ctrl+N)": "Nuut (Ctrl+N)",
    "New from &template": "Nuut vanaf &voorbeeld",
    "New from template": "Nuut vanaf voorbeeld",
    "Open": "Maak oop",
    "Open (Ctrl+O)": "Maak oop (Ctrl+O)",
    "Save": "Stoor",
    "Save (Ctrl+S)": "Stoor (Ctrl+S)",
    "Save as…": "Stoor as…",
    "Save as… (Ctrl+Shift+S)": "Stoor as… (Ctrl+Shift+S)",
    "Undo": "Ontdoen",
    "Undo (Ctrl+Z)": "Ontdoen (Ctrl+Z)",
    "Redo": "Herdoen",
    "Redo (Ctrl+Y)": "Herdoen (Ctrl+Y)",
    "Copy for Word": "Kopieer vir Word",
    "Copy the diagram, then paste it into Word (Ctrl+C)": (
        "Kopieer die diagram en plak dit in Word (Ctrl+C)"
    ),
    "Save picture": "Stoor prent",
    "Save the diagram as a picture file (Ctrl+E)": "Stoor die diagram as ’n prentlêer (Ctrl+E)",
    "Settings": "Instellings",
    "Snapping, grid and look of the diagram": "Vasklik, rooster en voorkoms van die diagram",
    "Delete": "Vee uit",
    "Delete (Del)": "Vee uit (Del)",
    "Delete shape": "Vee vorm uit",
    "Duplicate": "Dupliseer",
    "Duplicate (Ctrl+D)": "Dupliseer (Ctrl+D)",
    "Show grid": "Wys rooster",
    "Protractor": "Gradeboog",
    "Flip protractor": "Draai gradeboog om",
    "Lay a protractor over the diagram to show how to measure an angle (Ctrl+Shift+P)": (
        "Plaas 'n gradeboog oor die diagram om te wys hoe om 'n hoek te meet (Ctrl+Shift+P)"
    ),
    "Flip over": "Draai om",
    "Reverse scale": "Keer die skaal om",
    "Reverse protractor scale": "Keer die gradeboogskaal om",
    "Turn flat": "Maak gelyk",
    "Hide protractor": "Versteek gradeboog",
    "Show grid (Ctrl+G)": "Wys rooster (Ctrl+G)",
    "Zoom in": "Zoem in",
    "Zoom in (Ctrl++)": "Zoem in (Ctrl++)",
    "Zoom out": "Zoem uit",
    "Zoom out (Ctrl+-)": "Zoem uit (Ctrl+-)",
    "Fit": "Pas in",
    "Fit (Ctrl+0)": "Pas in (Ctrl+0)",
    "Quick tour": "Vinnige toer",
    "About Geometry Studio": "Oor Geometry Studio",
    "Untitled - Geometry Studio": "Titelloos - Geometry Studio",
    # Settings pop-up
    "Stick to other shapes": "Klik vas aan ander vorms",
    "Corners jump onto other shapes' points and lines (Ctrl+B)": (
        "Hoeke spring na ander vorms se punte en lyne (Ctrl+B)"
    ),
    "Snap to grid": "Klik vas aan rooster",
    "Turn in steps of": "Draai in stappe van",
    "Look of diagram": "Voorkoms van diagram",
    "How the diagram is drawn": "Hoe die diagram geteken word",
    "Colour scheme": "Kleurskema",
    "Language": "Taal",
    "Whole numbers only": "Net heelgetalle",
    "Lengths in whole centimetres and angles in whole degrees, where the shape allows.": (
        "Lengtes in heel sentimeter en hoeke in hele grade, waar die vorm dit toelaat."
    ),
    "Needs an equal side: attach the shape to a square or rectangle.": (
        "Het ’n gelyke sy nodig: heg die vorm aan ’n vierkant of reghoek vas."
    ),
    "Needs a parallel side: attach the shape to a square or rectangle.": (
        "Het ’n ewewydige sy nodig: heg die vorm aan ’n vierkant of reghoek vas."
    ),
    "This diagram": "Hierdie diagram",
    "Automatic (arc, square at 90°)": "Outomaties (boog, vierkantjie by 90°)",
    "Angle mark (automatic)": "Hoekmerk (outomaties)",
    "Open &recent": "Maak &onlangse oop",
    "No recent files": "Geen onlangse lêers nie",
    "Look of this shape": "Voorkoms van hierdie vorm",
    "Leave a box empty to use the same look as the rest of the diagram.": (
        "Los ’n blokkie leeg om dieselfde voorkoms as die res van die diagram te gebruik."
    ),
    "Line thickness (mm)": "Lyndikte (mm)",
    "Text size (pt)": "Teksgrootte (pt)",
    "Angle arc size (mm)": "Grootte van hoekboog (mm)",
    "Equal-side mark length (mm)": "Lengte van merke vir gelyke sye (mm)",
    "Colour": "Kleur",
    "Back to the diagram's look": "Terug na die diagram se voorkoms",
    "Untitled": "Titelloos",
    "Print-ready geometry diagrams for maths papers.": (
        "Drukgereed meetkundediagramme vir wiskundevraestelle."
    ),
    "Free software under the MIT licence.": "Gratis sagteware onder die MIT-lisensie.",
    "Automatic": "Outomaties",
    "Light": "Lig",
    "Dark": "Donker",
    "Customise…": "Pas aan…",
    "Keep this look…": "Behou hierdie voorkoms…",
    "Hold Shift while dragging to switch snapping off.": (
        "Hou Shift in terwyl jy sleep om vasklik af te skakel."
    ),
    "Off": "Af",
    "1 mm": "1 mm",
    "5 mm": "5 mm",
    "Exam (black & white)": "Eksamen (swart en wit)",
    "Bold (projector)": "Vet (projektor)",
    "Colour (worksheet)": "Kleur (werkblad)",
    "Comma (7,5)": "Komma (7,5)",
    "Point (7.5)": "Punt (7.5)",
    # Start card
    "<span style='font-size:20pt; font-weight:600'>Let's draw a diagram</span>": (
        "<span style='font-size:20pt; font-weight:600'>Kom ons teken ’n diagram</span>"
    ),
    "<b>1.</b> Pick a shape from the list on the left.<br>"
    "<b>2.</b> Drag the blue squares to change it, or type exact sizes in the panel "
    "that opens on the right.<br>"
    "<b>3.</b> Press <b>Copy for Word</b>, then paste into your paper.": (
        "<b>1.</b> Kies ’n vorm uit die lys aan die linkerkant.<br>"
        "<b>2.</b> Sleep die blou vierkante om dit te verander, of tik presiese groottes "
        "in die paneel wat regs oopmaak.<br>"
        "<b>3.</b> Druk <b>Kopieer vir Word</b> en plak dit in jou vraestel."
    ),
    "Or start from an example": "Of begin met ’n voorbeeld",
    "Open a saved diagram": "Maak ’n gestoorde diagram oop",
    "Isosceles triangle: find x": "Gelykbenige driehoek: bepaal x",
    "Right triangle with altitude": "Reghoekige driehoek met hoogtelyn",
    "Parallel lines": "Ewewydige lyne",
    "Rectangle with diagonals": "Reghoek met hoeklyne",
    "Exterior angle": "Buitehoek",
    # Shape list
    "<span style='font-size:13pt; font-weight:600'>Add a shape</span>": (
        "<span style='font-size:13pt; font-weight:600'>Voeg ’n vorm by</span>"
    ),
    "Search, e.g. parallel": "Soek, bv. ewewydig",
    "Triangles": "Driehoeke",
    "Quadrilaterals": "Vierhoeke",
    "Polygons": "Veelhoeke",
    "Circles": "Sirkels",
    "Lines & Angles": "Lyne en hoeke",
    "Scalene": "Ongelyksydig",
    "Isosceles": "Gelykbenig",
    "Equilateral": "Gelyksydig",
    "Right-angled": "Reghoekig",
    "Right-angled isosceles": "Reghoekig gelykbenig",
    "Acute": "Skerphoekig",
    "Obtuse": "Stomphoekig",
    "Square": "Vierkant",
    "Rectangle": "Reghoek",
    "Parallelogram": "Parallelogram",
    "Rhombus": "Ruit",
    "Trapezium": "Trapesium",
    "Kite": "Vlieër",
    "Irregular": "Onreëlmatig",
    "Pentagon": "Vyfhoek",
    "Hexagon": "Seshoek",
    "Heptagon": "Sewehoek",
    "Octagon": "Agthoek",
    "Nonagon": "Negehoek",
    "Decagon": "Tienhoek",
    "Circle": "Sirkel",
    "Radius": "Radius",
    "Diameter": "Middellyn",
    "Chord": "Koord",
    "Tangent": "Raaklyn",
    "Sector": "Sektor",
    "Segment": "Segment",
    "Central angle": "Middelpuntshoek",
    "Inscribed angle": "Omtrekshoek",
    "Cyclic quadrilateral": "Koordevierhoek",
    "Angle": "Hoek",
    "Acute angle": "Skerphoek",
    "Right angle": "Regte hoek",
    "Obtuse angle": "Stomphoek",
    "Straight angle": "Gestrekte hoek",
    "Reflex angle": "Inspringende hoek",
    "Revolution angle": "Volle draai",
    "Right": "Reg",
    "Straight": "Gestrek",
    "Reflex": "Inspringend",
    "Revolution": "Volle draai",
    "Angles on a straight line": "Hoeke op ’n reguit lyn",
    "Angles around a point": "Hoeke om ’n punt",
    "Vertically opposite angles": "Regoorstaande hoeke",
    "Perpendicular lines": "Loodregte lyne",
    "Parallel lines and transversal": "Ewewydige lyne en dwarslyn",
    "Three parallel lines": "Drie ewewydige lyne",
    "Corresponding angles": "Ooreenkomstige hoeke",
    "Alternate angles": "Verwisselende hoeke",
    "Co-interior angles": "Ko-binnehoeke",
    "Line segment": "Lynstuk",
    "Ray": "Straal",
    "Line": "Lyn",
    # Right-hand panel
    "<b>Diagram</b>": "<b>Diagram</b>",
    'Add "Not drawn to scale"': "Voeg “Nie volgens skaal geteken nie” by",
    "Note": "Nota",
    "Decimals": "Desimale",
    "Click a shape to edit it, or add one from the list on the left.": (
        "Klik op ’n vorm om dit te wysig, of voeg een by uit die lys aan die linkerkant."
    ),
    "Type exact sizes below, or drag the blue squares on the diagram.": (
        "Tik presiese groottes hieronder, of sleep die blou vierkante op die diagram."
    ),
    "Redraw to match": "Teken weer om te pas",
    "Sizes": "Groottes",
    "Name the corners": "Benoem die hoekpunte",
    "Mark the angles": "Merk die hoeke",
    "Label the sides": "Benoem die sye",
    "More things to add": "Meer om by te voeg",
    "Shape and size": "Vorm en grootte",
    "Name the ends of the rays": "Benoem die punte van die strale",
    "Name the lines": "Benoem die lyne",
    "Size and name": "Grootte en naam",
    "Add chords, tangents and angles": "Koorde, raaklyne en hoeke",
    "Type": "Tipe",
    "Shading": "Skakering",
    "No shading": "Geen skakering",
    "Grey shading": "Grys skakering",
    "Hatching": "Arseer",
    "None": "Geen",
    "Grey": "Grys",
    "Hatched": "Gearseer",
    "Side lengths (cm)": "Sylengtes (cm)",
    "Angles (degrees)": "Hoeke (grade)",
    "Right angle at": "Regte hoek by",
    "Apex": "Top",
    "Label": "Byskrif",
    "Vertex label": "Hoekpuntbyskrif",
    "Italic": "Skuinsdruk",
    "Dot": "Kolletjie",
    "Dot at this corner": "Kolletjie by hierdie hoekpunt",
    "Dot at vertex": "Kolletjie by hoekpunt",
    "Mark": "Merk",
    "Arc": "Boog",
    "Arcs": "Boë",
    "Radius (mm)": "Radius (mm)",
    "Radius (cm)": "Radius (cm)",
    "Show": "Wys",
    "Show size": "Wys grootte",
    "Show sizes of marked angles": "Wys groottes van gemerkte hoeke",
    "Show the angle size": "Wys die hoekgrootte",
    "Shade": "Skakeer",
    "Show length": "Wys lengte",
    "Show the length": "Wys die lengte",
    "Show the measured length": "Wys die gemete lengte",
    "Keep the label level": "Hou die byskrif horisontaal",
    "Equal-side marks": "Merke vir gelyke sye",
    "Ticks": "Merke",
    "Parallel arrows": "Ewewydigheidspyltjies",
    "Arrows": "Pyltjies",
    "Point the arrows the other way": "Laat die pyltjies die ander kant toe wys",
    "Dot at the middle": "Kolletjie in die middel",
    "Dot at midpoint": "Kolletjie by middelpunt",
    "Midpoint label": "Middelpuntbyskrif",
    "Diagonals": "Hoeklyne",
    "Construction lines": "Konstruksielyne",
    "Add": "Voeg by",
    "Remove": "Verwyder",
    "Highlight": "Beklemtoon",
    "Highlight a pair": "Beklemtoon ’n paar",
    "Choose a pair…": "Kies ’n paar…",
    "Add a ray": "Voeg ’n straal by",
    "Remove this arm": "Verwyder hierdie arm",
    "Add a feature…": "Voeg ’n kenmerk by…",
    "Add parallel line through opposite vertex": ("Voeg ewewydige lyn deur oorstaande hoekpunt by"),
    "Draw the circle": "Teken die sirkel",
    "Show the centre": "Wys die middelpunt",
    "Show centre": "Wys middelpunt",
    "Dot at the centre": "Kolletjie by die middelpunt",
    "Centre": "Middelpunt",
    "Centre label": "Middelpuntbyskrif",
    "Centre point": "Middelpunt",
    "Radii": "Radiusse",
    "All": "Almal",
    "Radius and right angle": "Radius en regte hoek",
    "Angle at centre (°)": "Hoek by middelpunt (°)",
    "Angle at the centre, between A and B": "Hoek by die middelpunt, tussen A en B",
    "Size (°)": "Grootte (°)",
    "Length (cm)": "Lengte (cm)",
    "Line length (cm)": "Lyn se lengte (cm)",
    "Half length (mm)": "Halwe lengte (mm)",
    "Spacing (cm)": "Spasiëring (cm)",
    "Transversal": "Dwarslyn",
    "Transversal (°)": "Dwarslyn (°)",
    "Crossing label": "Snypuntbyskrif",
    "Dot where they cross": "Kolletjie waar hulle sny",
    "Dot at end": "Kolletjie aan die punt",
    "Start label": "Beginbyskrif",
    "End label": "Eindbyskrif",
    "Line label": "Lynbyskrif",
    "Line colour": "Lynkleur",
    "Line thickness": "Lyndikte",
    "Line width": "Lyndikte",
    "Arrowhead": "Pylpunt",
    "Main": "Hoof",
    "Line 1": "Lyn 1",
    "Line 2": "Lyn 2",
    "Line 3": "Lyn 3",
    "Arm 1": "Arm 1",
    "Arm 2": "Arm 2",
    "Arm 3": "Arm 3",
    "Arm 4": "Arm 4",
    "Point 1 label": "Punt 1 se byskrif",
    "Point 2 label": "Punt 2 se byskrif",
    "Point 3 label": "Punt 3 se byskrif",
    "Point 4 label": "Punt 4 se byskrif",
    "Point 1 at (°)": "Punt 1 by (°)",
    "Point 2 at (°)": "Punt 2 by (°)",
    "Point 3 at (°)": "Punt 3 by (°)",
    "Point 4 at (°)": "Punt 4 by (°)",
    "Solid": "Ononderbroke",
    "Dashed": "Gebreek",
    "Dotted": "Gestippel",
    "Solid line": "Ononderbroke lyn",
    "Dashed line": "Gebreekte lyn",
    "Dotted line": "Gestippelde lyn",
    "Corresponding angles 1": "Ooreenkomstige hoeke 1",
    "Corresponding angles 2": "Ooreenkomstige hoeke 2",
    "Corresponding angles 3": "Ooreenkomstige hoeke 3",
    "Corresponding angles 4": "Ooreenkomstige hoeke 4",
    "Alternate angles 1": "Verwisselende hoeke 1",
    "Alternate angles 2": "Verwisselende hoeke 2",
    "Co-interior angles 1": "Ko-binnehoeke 1",
    "Co-interior angles 2": "Ko-binnehoeke 2",
    "Line 1: above, left": "Lyn 1: bo, links",
    "Line 1: above, right": "Lyn 1: bo, regs",
    "Line 1: below, left": "Lyn 1: onder, links",
    "Line 1: below, right": "Lyn 1: onder, regs",
    "Line 2: above, left": "Lyn 2: bo, links",
    "Line 2: above, right": "Lyn 2: bo, regs",
    "Line 2: below, left": "Lyn 2: onder, links",
    "Line 2: below, right": "Lyn 2: onder, regs",
    "Line 3: above, left": "Lyn 3: bo, links",
    "Line 3: above, right": "Lyn 3: bo, regs",
    "Line 3: below, left": "Lyn 3: onder, links",
    "Line 3: below, right": "Lyn 3: onder, regs",
    "Type a number from 0 to 3": "Tik ’n getal van 0 tot 3",
    "Type a number from 1 to 3": "Tik ’n getal van 1 tot 3",
    "Type a number from 2 to 3": "Tik ’n getal van 2 tot 3",
    "Type a number from 5 to 10": "Tik ’n getal van 5 tot 10",
    # Context menus and the bar under a shape
    "This side": "Hierdie sy",
    "This angle": "Hierdie hoek",
    "This corner": "Hierdie hoekpunt",
    "No angle mark": "Geen hoekmerk",
    "Single arc": "Enkelboog",
    "Double arc (for equal angles)": "Dubbelboog (vir gelyke hoeke)",
    "Triple arc (for equal angles)": "Drievoudige boog (vir gelyke hoeke)",
    "Right angle (little square)": "Regte hoek (vierkantjie)",
    "No equal-side marks": "Geen merke vir gelyke sye",
    "One equal-side mark": "Een merk vir gelyke sye",
    "Two equal-side marks": "Twee merke vir gelyke sye",
    "Three equal-side marks": "Drie merke vir gelyke sye",
    "No parallel arrows": "Geen ewewydigheidspyltjies",
    "Parallel arrow >": "Ewewydigheidspyltjie >",
    "Parallel arrows >>": "Ewewydigheidspyltjies >>",
    "Parallel arrows >>>": "Ewewydigheidspyltjies >>>",
    "Copy this shape (Ctrl+D)": "Kopieer hierdie vorm (Ctrl+D)",
    "Flip left to right": "Keer links na regs om",
    "Turn a little (or drag the round handle)": "Draai effens (of sleep die ronde handvatsel)",
    "Delete this shape (Delete key)": "Vee hierdie vorm uit (Delete-sleutel)",
    "Flip ↔": "Keer om ↔",
    "Flip ↕": "Keer om ↕",
    # Constructions and exterior angles
    "Altitude from A": "Hoogtelyn vanaf A",
    "Altitude from B": "Hoogtelyn vanaf B",
    "Altitude from C": "Hoogtelyn vanaf C",
    "Median from A": "Swaartelyn vanaf A",
    "Median from B": "Swaartelyn vanaf B",
    "Median from C": "Swaartelyn vanaf C",
    "Angle bisector from A": "Hoekhalveerder vanaf A",
    "Angle bisector from B": "Hoekhalveerder vanaf B",
    "Angle bisector from C": "Hoekhalveerder vanaf C",
    "Diagonal AC": "Hoeklyn AC",
    "Diagonal BD": "Hoeklyn BD",
    # Export and style dialogs
    "Draft (150)": "Konsep (150)",
    "Print quality (300), recommended": "Drukkwaliteit (300), aanbeveel",
    "Very high (600)": "Baie hoog (600)",
    "PNG picture (best for Word)": "PNG-prent (die beste vir Word)",
    "SVG drawing (sharp at any size)": "SVG-tekening (skerp teen enige grootte)",
    "PDF (sharp at any size)": "PDF (skerp teen enige grootte)",
    "Picture type": "Prenttipe",
    "Quality": "Gehalte",
    "Transparent background": "Deursigtige agtergrond",
    "Space around it": "Spasie rondom",
    "Size": "Grootte",
    "Make it exactly": "Maak dit presies",
    "Only the selected shape": "Net die gekose vorm",
    "Not sure? Leave everything as it is: that gives a sharp picture that pastes into Word at "
    "the right size. A fixed width resizes the drawing but keeps the text and line thickness "
    "the same.": (
        "Nie seker nie? Los alles soos dit is: dit gee ’n skerp prent wat in Word op die regte "
        "grootte inplak. ’n Vaste breedte verander die tekening se grootte, maar die teks en "
        "lyndikte bly dieselfde."
    ),
    "Drawing style": "Tekenstyl",
    "These settings apply to the whole diagram. To change just one shape, use “Look of this shape” in its panel.": (
        "Hierdie instellings geld vir die hele diagram. Om net een vorm te verander, gebruik "
        "“Voorkoms van hierdie vorm” in sy paneel."
    ),
    "Text size": "Teksgrootte",
    "Angle arc size": "Grootte van hoekboog",
    "Equal-side mark length": "Lengte van merke vir gelyke sye",
    "Gap between dashes": "Spasie tussen streepies",
    "Shading colour": "Skakeringkleur",
    "Font size": "Lettergrootte",
    "Angle arc radius": "Radius van hoekboog",
    "Tick length": "Lengte van merke",
    "Dash length": "Lengte van streepies",
    "Dash gap": "Spasie tussen streepies",
    "OK": "OK",
    "Cancel": "Kanselleer",
    "Discard": "Gooi weg",
    "Yes": "Ja",
    "No": "Nee",
    # Tour
    "Pick a shape": "Kies ’n vorm",
    "Change it": "Verander dit",
    "Fine-tune": "Verfyn dit",
    "Use it in your paper": "Gebruik dit in jou vraestel",
    "Keep your work": "Bewaar jou werk",
    "<span style='font-size:14pt; font-weight:600'>Pick a shape</span>": (
        "<span style='font-size:14pt; font-weight:600'>Kies ’n vorm</span>"
    ),
    "<span style='font-size:14pt; font-weight:600'>Change it</span>": (
        "<span style='font-size:14pt; font-weight:600'>Verander dit</span>"
    ),
    "<span style='font-size:14pt; font-weight:600'>Fine-tune</span>": (
        "<span style='font-size:14pt; font-weight:600'>Verfyn dit</span>"
    ),
    "<span style='font-size:14pt; font-weight:600'>Use it in your paper</span>": (
        "<span style='font-size:14pt; font-weight:600'>Gebruik dit in jou vraestel</span>"
    ),
    "<span style='font-size:14pt; font-weight:600'>Keep your work</span>": (
        "<span style='font-size:14pt; font-weight:600'>Bewaar jou werk</span>"
    ),
    "<span style='font-size:14pt; font-weight:600'>Settings</span>": (
        "<span style='font-size:14pt; font-weight:600'>Instellings</span>"
    ),
    "Click any shape in the list to add it to your diagram. Type in the search box to find one "
    "quickly, for example <b>parallel</b>.": (
        "Klik op enige vorm in die lys om dit by jou diagram te voeg. Tik in die soekblokkie om "
        "vinnig een te vind, byvoorbeeld <b>ewewydig</b>."
    ),
    "Drag the <b>blue squares</b> to reshape. Drag the shape to move it. Drag a letter to move "
    "it, or double-click a letter to retype it. Right-click a corner or side for more marks.": (
        "Sleep die <b>blou vierkante</b> om die vorm te verander. Sleep die vorm om dit te "
        "skuif. Sleep ’n letter om dit te skuif, of dubbelklik op ’n letter om dit oor te tik. "
        "Regsklik op ’n hoek of sy vir meer merke."
    ),
    "Click a shape and a panel opens on the right. Type exact lengths and angles there, name "
    "the corners, mark equal angles and label the sides. Click a side or an angle on the "
    "diagram to jump to it.": (
        "Klik op ’n vorm en ’n paneel maak regs oop. Tik daar presiese lengtes en hoeke, "
        "benoem die hoekpunte, merk gelyke hoeke en benoem die sye. Klik op ’n sy of ’n hoek "
        "op die diagram om daarheen te spring."
    ),
    "Press <b>Copy for Word</b>, then paste into your document. <b>Save picture</b> makes a "
    "file instead.": (
        "Druk <b>Kopieer vir Word</b> en plak dit in jou dokument. <b>Stoor prent</b> maak eerder "
        "’n lêer."
    ),
    "<b>Save</b> keeps the diagram as a file you can open again later.": (
        "<b>Stoor</b> bewaar die diagram as ’n lêer wat jy later weer kan oopmaak."
    ),
    "Snapping, the grid and the look of the diagram are here. Hold <b>Shift</b> while dragging "
    "to switch snapping off. Find this tour again under <b>Help</b>.": (
        "Vasklik, die rooster en die voorkoms van die diagram is hier. Hou <b>Shift</b> in terwyl "
        "jy sleep om vasklik af te skakel. Jy kry hierdie toer weer onder <b>Hulp</b>."
    ),
    "Skip tour": "Slaan toer oor",
    "Back": "Terug",
    "Next": "Volgende",
    "Done": "Klaar",
    # Hints, warnings and messages
    "Click a shape in the list on the left to add it to your diagram.": (
        "Klik op ’n vorm in die lys links om dit by jou diagram te voeg."
    ),
    "Drag a blue square to reshape. Drag the shape to move it. Right-click a corner or side to "
    "add marks. Drag a letter to move it.": (
        "Sleep ’n blou vierkant om die vorm te verander. Sleep die vorm om dit te skuif. "
        "Regsklik op ’n hoek of sy om merke by te voeg. Sleep ’n letter om dit te skuif."
    ),
    "Unsaved changes": "Ongestoorde veranderinge",
    "Save your changes to this diagram first?": "Stoor eers jou veranderinge aan hierdie diagram?",
    "Save style": "Stoor styl",
    "Name for this style:": "Naam vir hierdie styl:",
    "That name belongs to a built-in style.": "Daardie naam behoort aan ’n ingeboude styl.",
    "Export": "Voer uit",
    "Export failed": "Uitvoer het misluk",
    "Geometry Studio projects (*.geostudio)": "Geometry Studio-projekte (*.geostudio)",
    "This file is not a Geometry Studio project.": "Hierdie lêer is nie ’n Geometry Studio-projek nie.",
    "This project file is damaged and cannot be opened.": (
        "Hierdie projeklêer is beskadig en kan nie oopgemaak word nie."
    ),
    "There is nothing to export yet.": "Daar is nog niks om uit te voer nie.",
    "The picture is too large at this DPI. Choose a lower DPI.": (
        "Die prent is te groot teen hierdie DPI. Kies ’n laer DPI."
    ),
    "There is not enough memory for a picture this large.": (
        "Daar is nie genoeg geheue vir só ’n groot prent nie."
    ),
    "Not drawn to scale": "Nie volgens skaal geteken nie",
    # Messages about impossible edits
    "The two shorter sides must add up to more than the longest side.": (
        "Die twee korter sye moet saam langer wees as die langste sy."
    ),
    "Those lengths give a triangle that is too flat to draw.": (
        "Daardie lengtes gee ’n driehoek wat te plat is om te teken."
    ),
    "The hypotenuse must be longer than the other sides.": (
        "Die skuinssy moet langer wees as die ander sye."
    ),
    "Every angle of an equilateral triangle is 60°.": "Elke hoek van ’n gelyksydige driehoek is 60°.",
    "The angles of a right-angled isosceles triangle are fixed.": (
        "Die hoeke van ’n reghoekige gelykbenige driehoek is vas."
    ),
    "This is the right angle. Change the triangle type to edit it.": (
        "Dit is die regte hoek. Verander die tipe driehoek om dit te wysig."
    ),
    "The angles of a triangle must add up to 180°.": "Die hoeke van ’n driehoek moet 180° wees.",
    "The angles of a regular polygon are fixed.": "Die hoeke van ’n reëlmatige veelhoek is vas.",
    "Perpendicular lines always meet at 90°.": "Loodregte lyne sny altyd teen 90°.",
    "This angle must be between 5° and 175°.": "Hierdie hoek moet tussen 5° en 175° wees.",
    "Rays cannot be added to this arrangement.": (
        "Strale kan nie by hierdie rangskikking gevoeg word nie."
    ),
    "There is no room for another ray.": "Daar is nie plek vir nog ’n straal nie.",
    "A straight line needs its two ends and at least one ray.": (
        "’n Reguit lyn het sy twee punte en ten minste een straal nodig."
    ),
    "Angles around a point need at least three rays.": (
        "Hoeke om ’n punt het ten minste drie strale nodig."
    ),
    "The angle must be between 15° and 165°.": "Die hoek moet tussen 15° en 165° wees.",
    "The angle must be between 1° and 359°.": "Die hoek moet tussen 1° en 359° wees.",
    "Those values do not give a shape that can be drawn.": (
        "Daardie waardes gee nie ’n vorm wat geteken kan word nie."
    ),
    "That length does not give a trapezium that can be drawn.": (
        "Daardie lengte gee nie ’n trapesium wat geteken kan word nie."
    ),
    "Every angle of this shape is 90°.": "Elke hoek van hierdie vorm is 90°.",
    "An angle must be between 1° and 359°.": "’n Hoek moet tussen 1° en 359° wees.",
    "This angle must be less than 180°.": "Hierdie hoek moet minder as 180° wees.",
    "Drag corner B or D to change this angle of a kite.": (
        "Sleep hoekpunt B of D om hierdie hoek van ’n vlieër te verander."
    ),
    "Drag the corner to make this angle reflex.": (
        "Sleep die hoekpunt om hierdie hoek inspringend te maak."
    ),
    "These side lengths cannot make a triangle: two sides must add up to more than the third.": (
        "Hierdie sylengtes kan nie ’n driehoek maak nie: twee sye moet saam langer wees as die "
        "derde."
    ),
}

PATTERNS: list[tuple[str, str]] = [
    (r"Angle ([A-Z][A-Z0-9']*)", "Hoek {0}"),
    (
        r"The radius is labelled (.+) but drawn (.+) cm\.",
        "Die radius is as {0} benoem, maar is {1} cm geteken.",
    ),
    (
        r"The diameter is labelled (.+) but drawn (.+) cm\.",
        "Die middellyn is as {0} benoem, maar is {1} cm geteken.",
    ),
    (
        r"The chord is labelled (.+) but drawn (.+) cm\.",
        "Die koord is as {0} benoem, maar is {1} cm geteken.",
    ),
    (
        r"The angle at the centre is labelled (.+) but drawn (.+)°\.",
        "Die hoek by die middelpunt is as {0} benoem, maar is {1}° geteken.",
    ),
    (
        r"An angle between the parallel lines is labelled (.+) but drawn (.+)°\.",
        "’n Hoek tussen die ewewydige lyne is as {0} benoem, maar is {1}° geteken.",
    ),
    (r"Choose a value between (.+) and (.+)\.", "Kies ’n waarde tussen {0} en {1}."),
    (r"Triangle ([A-Z']+)", "Driehoek {0}"),
    (r"Square ([A-Z']+)", "Vierkant {0}"),
    (r"Rectangle ([A-Z']+)", "Reghoek {0}"),
    (r"Parallelogram ([A-Z']+)", "Parallelogram {0}"),
    (r"Rhombus ([A-Z']+)", "Ruit {0}"),
    (r"Trapezium ([A-Z']+)", "Trapesium {0}"),
    (r"Kite ([A-Z']+)", "Vlieër {0}"),
    (r"Irregular quadrilateral ([A-Z']+)", "Onreëlmatige vierhoek {0}"),
    (r"Pentagon ([A-Z']+)", "Vyfhoek {0}"),
    (r"Hexagon ([A-Z']+)", "Seshoek {0}"),
    (r"Heptagon ([A-Z']+)", "Sewehoek {0}"),
    (r"Octagon ([A-Z']+)", "Agthoek {0}"),
    (r"Nonagon ([A-Z']+)", "Negehoek {0}"),
    (r"Decagon ([A-Z']+)", "Tienhoek {0}"),
    (r"Circle ([A-Z']+)", "Sirkel {0}"),
    (r"Line segment ([A-Z']+)", "Lynstuk {0}"),
    (r"Line ([A-Z']+)", "Lyn {0}"),
    (r"Ray ([A-Z']+)", "Straal {0}"),
    (r"Side ([A-Z']+)", "Sy {0}"),
    (r"Vertex ([A-Z']+)", "Hoekpunt {0}"),
    (r"Diagonal ([A-Z']+)", "Hoeklyn {0}"),
    (r"Exterior angle at ([A-Z']+)", "Buitehoek by {0}"),
    (r"Altitude from ([A-Z']+)", "Hoogtelyn vanaf {0}"),
    (r"Median from ([A-Z']+)", "Swaartelyn vanaf {0}"),
    (r"Angle bisector from ([A-Z']+)", "Hoekhalveerder vanaf {0}"),
    (r"Perpendicular bisector of ([A-Z']+)", "Middelloodlyn van {0}"),
    (r"Step (\d+) of (\d+)", "Stap {0} van {1}"),
    (r"⚠ (\d+) warnings?", "⚠ {0} waarskuwing(s)"),
    (r"Saved (.+)\.", "{0} is gestoor."),
    (r"Saved (.+)", "Gestoor: {0}"),
    (r"(.+) already exists\. Replace it\?", "{0} bestaan reeds. Vervang dit?"),
    (r"Could not save (.+): (.+)", "Kon nie {0} stoor nie: {1}"),
    (r"Could not read (.+): (.+)", "Kon nie {0} lees nie: {1}"),
    (r"Could not save the style: (.+)", "Kon nie die styl stoor nie: {0}"),
    (
        r"Copied at (\d+) DPI\. Paste into your document\.",
        "Gekopieer teen {0} DPI. Plak dit in jou dokument.",
    ),
    (r"Every side must be at least (.+) mm\.", "Elke sy moet minstens {0} mm wees."),
    (
        r"An angle of a triangle must be between (.+)° and 178°\.",
        "’n Hoek van ’n driehoek moet tussen {0}° en 178° wees.",
    ),
    (r"The length must be at least (.+) cm\.", "Die lengte moet minstens {0} cm wees."),
    (r"The radius must be at least (.+) cm\.", "Die radius moet minstens {0} cm wees."),
    (r"This side must be longer than (.+) cm\.", "Hierdie sy moet langer as {0} cm wees."),
    (r"This angle must be between 5° and (.+)°\.", "Hierdie hoek moet tussen 5° en {0}° wees."),
    (r"“(.*)” is not a number\.", "“{0}” is nie ’n getal nie."),
    (r"Unsupported file version: (.+)", "Nie-ondersteunde lêerweergawe: {0}"),
    (
        r"Side ([A-Z0-9']+) is labelled (.+) but drawn (.+) cm\.",
        "Sy {0} is as {1} benoem, maar is {2} cm lank geteken.",
    ),
    (
        r"Angle ([A-Z0-9']+) is labelled (.+) but drawn (.+)°\.",
        "Hoek {0} is as {1} benoem, maar is {2}° geteken.",
    ),
    (
        r"The labelled angles add up to (.+)°, not (\d+)°\.",
        "Die benoemde hoeke tel op tot {0}°, nie {1}° nie.",
    ),
    (
        r"The labelled angles on a straight line add up to (.+)°, not 180°\.",
        "Die benoemde hoeke op ’n reguit lyn tel op tot {0}°, nie 180° nie.",
    ),
    (
        r"The labelled angles round a point add up to (.+)°, not 360°\.",
        "Die benoemde hoeke om ’n punt tel op tot {0}°, nie 360° nie.",
    ),
]
