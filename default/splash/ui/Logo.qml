import QtQuick
import QtQuick.Shapes

// The Beararchy wordmark from site/wordmark.svg, shaded into five horizontal
// bands from the theme's accent to match the shutdown icon
// (omarchy-theme-logo-colors). Its 10-unit pixels sit on a 10px grid (106x14),
// about the 800px width of Plymouth's logo.png.
Item {
  id: logo

  property color color

  width: 1060
  height: 140

  readonly property string wordmarkPath: "M0 0h80v10h-80zM120 0h100v10h-100zM260 0h60v10h-60zM360 0h80v10h-80zM500 0h60v10h-60zM600 0h80v10h-80zM740 0h80v10h-80zM840 0h20v10h-20zM920 0h20v10h-20zM960 0h20v10h-20zM1040 0h20v10h-20zM0 10h80v10h-80zM120 10h100v10h-100zM260 10h60v10h-60zM360 10h80v10h-80zM500 10h60v10h-60zM600 10h80v10h-80zM740 10h80v10h-80zM840 10h20v10h-20zM920 10h20v10h-20zM960 10h20v10h-20zM1040 10h20v10h-20zM0 20h20v10h-20zM80 20h20v10h-20zM120 20h20v10h-20zM240 20h20v10h-20zM320 20h20v10h-20zM360 20h20v10h-20zM440 20h20v10h-20zM480 20h20v10h-20zM560 20h20v10h-20zM600 20h20v10h-20zM680 20h20v10h-20zM720 20h20v10h-20zM840 20h20v10h-20zM920 20h20v10h-20zM960 20h20v10h-20zM1040 20h20v10h-20zM0 30h20v10h-20zM80 30h20v10h-20zM120 30h20v10h-20zM240 30h20v10h-20zM320 30h20v10h-20zM360 30h20v10h-20zM440 30h20v10h-20zM480 30h20v10h-20zM560 30h20v10h-20zM600 30h20v10h-20zM680 30h20v10h-20zM720 30h20v10h-20zM840 30h20v10h-20zM920 30h20v10h-20zM960 30h20v10h-20zM1040 30h20v10h-20zM0 40h20v10h-20zM80 40h20v10h-20zM120 40h20v10h-20zM240 40h20v10h-20zM320 40h20v10h-20zM360 40h20v10h-20zM440 40h20v10h-20zM480 40h20v10h-20zM560 40h20v10h-20zM600 40h20v10h-20zM680 40h20v10h-20zM720 40h20v10h-20zM840 40h20v10h-20zM920 40h20v10h-20zM980 40h20v10h-20zM1020 40h20v10h-20zM0 50h20v10h-20zM80 50h20v10h-20zM120 50h20v10h-20zM240 50h20v10h-20zM320 50h20v10h-20zM360 50h20v10h-20zM440 50h20v10h-20zM480 50h20v10h-20zM560 50h20v10h-20zM600 50h20v10h-20zM680 50h20v10h-20zM720 50h20v10h-20zM840 50h20v10h-20zM920 50h20v10h-20zM980 50h20v10h-20zM1020 50h20v10h-20zM0 60h80v10h-80zM120 60h80v10h-80zM240 60h100v10h-100zM360 60h80v10h-80zM480 60h100v10h-100zM600 60h80v10h-80zM720 60h20v10h-20zM840 60h100v10h-100zM1000 60h20v10h-20zM0 70h80v10h-80zM120 70h80v10h-80zM240 70h100v10h-100zM360 70h80v10h-80zM480 70h100v10h-100zM600 70h80v10h-80zM720 70h20v10h-20zM840 70h100v10h-100zM1000 70h20v10h-20zM0 80h20v10h-20zM80 80h20v10h-20zM120 80h20v10h-20zM240 80h20v10h-20zM320 80h20v10h-20zM360 80h20v10h-20zM400 80h20v10h-20zM480 80h20v10h-20zM560 80h20v10h-20zM600 80h20v10h-20zM640 80h20v10h-20zM720 80h20v10h-20zM840 80h20v10h-20zM920 80h20v10h-20zM1000 80h20v10h-20zM0 90h20v10h-20zM80 90h20v10h-20zM120 90h20v10h-20zM240 90h20v10h-20zM320 90h20v10h-20zM360 90h20v10h-20zM400 90h20v10h-20zM480 90h20v10h-20zM560 90h20v10h-20zM600 90h20v10h-20zM640 90h20v10h-20zM720 90h20v10h-20zM840 90h20v10h-20zM920 90h20v10h-20zM1000 90h20v10h-20zM0 100h20v10h-20zM80 100h20v10h-20zM120 100h20v10h-20zM240 100h20v10h-20zM320 100h20v10h-20zM360 100h20v10h-20zM420 100h20v10h-20zM480 100h20v10h-20zM560 100h20v10h-20zM600 100h20v10h-20zM660 100h20v10h-20zM720 100h20v10h-20zM840 100h20v10h-20zM920 100h20v10h-20zM1000 100h20v10h-20zM0 110h20v10h-20zM80 110h20v10h-20zM120 110h20v10h-20zM240 110h20v10h-20zM320 110h20v10h-20zM360 110h20v10h-20zM420 110h20v10h-20zM480 110h20v10h-20zM560 110h20v10h-20zM600 110h20v10h-20zM660 110h20v10h-20zM720 110h20v10h-20zM840 110h20v10h-20zM920 110h20v10h-20zM1000 110h20v10h-20zM0 120h80v10h-80zM120 120h100v10h-100zM240 120h20v10h-20zM320 120h20v10h-20zM360 120h20v10h-20zM440 120h20v10h-20zM480 120h20v10h-20zM560 120h20v10h-20zM600 120h20v10h-20zM680 120h20v10h-20zM740 120h80v10h-80zM840 120h20v10h-20zM920 120h20v10h-20zM1000 120h20v10h-20zM0 130h80v10h-80zM120 130h100v10h-100zM240 130h20v10h-20zM320 130h20v10h-20zM360 130h20v10h-20zM440 130h20v10h-20zM480 130h20v10h-20zM560 130h20v10h-20zM600 130h20v10h-20zM680 130h20v10h-20zM740 130h80v10h-80zM840 130h20v10h-20zM920 130h20v10h-20zM1000 130h20v10h-20z"

  // Same five-step lightness and saturation curve as omarchy-theme-logo-colors,
  // mapped onto the wordmark's 14-row pixel grid (rows 0..2, 3..4, 5..7, 8..9, 10..13).
  readonly property var bands: {
    const h = color.hslHue < 0 ? 0 : color.hslHue
    const l = color.hslLightness
    const s = color.hslSaturation
    const mid = Math.max(0.45, Math.min(0.72, l))
    return [
      { start: 0, end: 3, color: Qt.hsla(h, s, Math.min(0.92, mid + (1 - mid) * 0.62), 1) },
      { start: 3, end: 5, color: Qt.hsla(h, s, Math.min(0.84, mid + (1 - mid) * 0.30), 1) },
      { start: 5, end: 8, color: Qt.hsla(h, s, mid, 1) },
      { start: 8, end: 10, color: Qt.hsla(h, s * 0.65, Math.max(0.28, mid * 0.66), 1) },
      { start: 10, end: 14, color: Qt.hsla(h, s * 0.50, Math.max(0.18, mid * 0.38), 1) }
    ]
  }

  Repeater {
    model: logo.bands

    Item {
      required property var modelData

      x: 0
      y: logo.height * modelData.start / 14
      width: logo.width
      height: logo.height * modelData.end / 14 - y

      clip: true

      Shape {
        y: -parent.y
        width: logo.width
        height: logo.height

        ShapePath {
          fillColor: modelData.color
          strokeColor: "transparent"
          fillRule: ShapePath.OddEvenFill
          scale: Qt.size(logo.width / 1060, logo.height / 140)

          PathSvg {
            path: logo.wordmarkPath
          }
        }
      }
    }
  }
}
