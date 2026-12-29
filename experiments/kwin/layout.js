// Replace the stock Plasma panels with one floating panel holding the preview applet.
var existing = panels();
for (var i = 0; i < existing.length; i++) existing[i].remove();

var panel = new Panel;
panel.location = "bottom";
panel.height = 120;
panel.alignment = "center";
panel.lengthMode = "fit";
panel.floating = true;
panel.hiding = "none";
panel.addWidget("com.openstudiosco.blackswan.previews");
