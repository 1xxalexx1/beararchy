import QtQuick
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "Model.js" as Model

// The tower: one window per bearcub conductor run, read from
// omarchy-tower-status. Lit is working, dim is idle, red is waiting for
// approval, grey is failed or stale (the conductor stopped heartbeating). Hover lists the runs; click opens the log of the
// first run that has one in a terminal.
BarWidget {
  id: root
  moduleName: "omarchy.tower-hud"

  property var agents: []
  readonly property var windows: Model.windowStates(agents)

  readonly property color workingColor: bar ? bar.barForeground : Commons.Color.foreground
  readonly property color idleColor: Qt.rgba(workingColor.r, workingColor.g, workingColor.b, 0.35)
  readonly property color waitingColor: Commons.Color.urgent
  readonly property color failedColor: Qt.rgba(0.5, 0.5, 0.5, 1)

  function colorFor(state) {
    if (state === "working") return workingColor
    if (state === "idle") return idleColor
    if (state === "waiting") return waitingColor
    return failedColor
  }

  function refresh() {
    if (!statusProc.running) statusProc.running = true
  }

  function openLog() {
    var command = Model.openLogCommand(Model.clickTarget(agents))
    if (command !== "" && root.bar) root.bar.run(command)
  }

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  ShellIpc {
    target: "omarchy.tower-hud"

    function refresh(): void { root.broadcast("refresh") }
  }

  Process {
    id: statusProc
    command: ["omarchy-tower-status"]
    stdout: StdioCollector {
      onStreamFinished: root.agents = Model.parseStatus(text).agents
    }
  }

  Timer {
    interval: 5000
    running: true
    repeat: true
    triggeredOnStart: true
    onTriggered: root.refresh()
  }

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    slotSize: Style.bar.statusSlot
    tooltipText: Model.tooltipText(root.agents)
    hasVisualContent: true
    onPressed: function(b) {
      if (b === Qt.MiddleButton) root.refresh()
      else root.openLog()
    }

    iconComponent: Component {
      Item {
        // Battlements on top, then up to three rows of three windows.
        id: glyph
        width: Style.bar.iconCanvas
        height: Style.bar.iconCanvas
        readonly property real cell: width / 9

        Row {
          x: glyph.cell
          spacing: glyph.cell
          Repeater {
            model: 3
            Rectangle { width: glyph.cell; height: glyph.cell; color: root.idleColor }
          }
        }

        Grid {
          x: glyph.cell
          y: glyph.cell * 2
          columns: 3
          spacing: glyph.cell
          Repeater {
            model: Model.maxWindows
            Rectangle {
              required property int index
              width: glyph.cell * 1.5
              height: glyph.cell * 1.5
              radius: 1
              readonly property bool used: index < root.windows.length
              color: used ? root.colorFor(root.windows[index]) : "transparent"
              border.width: used ? 0 : 1
              border.color: root.idleColor
            }
          }
        }
      }
    }
  }
}
