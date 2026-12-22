// HammerDeck heading: Rajdhani Bold capitals in HammerDeck red, with a soft glow
// (the HammerDeck OS look: letter-spacing 0.14em, #ff3b2f, a 12 px glow)
import QtQuick
import QtQuick.Effects
import org.kde.kirigami as Kirigami

Kirigami.Heading {
    level: 4
    color: "#ff3b2f"
    font.family: "Rajdhani"
    font.weight: Font.Bold
    font.capitalization: Font.AllUppercase
    font.letterSpacing: font.pixelSize * 0.14
    layer.enabled: true
    layer.effect: MultiEffect {
        shadowEnabled: true
        shadowColor: Qt.rgba(1, 0.23, 0.18, 0.45)
        shadowBlur: 0.6
        shadowHorizontalOffset: 0
        shadowVerticalOffset: 0
        autoPaddingEnabled: true
    }
}
