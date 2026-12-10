// HammerDeck dock: a floating bar centered at the bottom of the screen.
// Start menu, pinned and open apps, CPU/GPU readout, system tray, clock.
//
// Used two ways:
//  - as the Global Theme's default layout, for new users
//  - by /usr/libexec/hammerdeck/desktop-dock, once, for existing users. That
//    sets HD_MIGRATE = true first: the old bottom taskbar is replaced, and its
//    pinned apps are kept.
var migrate = (typeof HD_MIGRATE !== "undefined") && HD_MIGRATE;

var launchers = [
    "preferred://filemanager",
    "preferred://browser",
    "applications:steam.desktop",
    "applications:hammerdeck-retro-mode.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
];

if (migrate) {
    var old = panels();
    for (var i = 0; i < old.length; i++) {
        var p = old[i];
        if (p.location !== "bottom") continue;
        var ws = p.widgets();
        for (var j = 0; j < ws.length; j++) {
            var t = ws[j].type;
            if (t === "org.kde.plasma.icontasks" || t === "org.kde.plasma.taskmanager") {
                ws[j].currentConfigGroup = ["General"];
                var l = ws[j].readConfig("launchers", "");
                if (l && String(l).trim() !== "") {
                    launchers = (typeof l === "string") ? l.split(",") : l;
                }
            }
        }
        p.remove();
    }
}

var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.ceil(gridUnit * 2.9 / 2);
panel.floating = true;
panel.lengthMode = "fit";
panel.alignment = "center";
panel.hiding = "none";

var menu = panel.addWidget("org.hammerdeck.startmenu");

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", launchers);
tasks.writeConfig("maxStripes", 1);
tasks.writeConfig("iconSpacing", 2);
tasks.reloadConfig();

panel.addWidget("org.hammerdeck.readout");
panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateDisplayFormat", "BelowTime");
clock.writeConfig("dateFormat", "shortDate");
clock.reloadConfig();

if (!migrate) {
    var desktops = desktopsForActivity(currentActivity());
    for (var k = 0; k < desktops.length; k++) {
        desktops[k].wallpaperPlugin = "org.kde.image";
    }
}
