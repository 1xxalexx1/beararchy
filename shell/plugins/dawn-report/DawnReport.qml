import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import QtQuick
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "Model.js" as Model

// The dawn report: what the night shift did, shown over everything when the
// night ends. Reads `omarchy-night-shift report --json`. Escape, Enter, or a
// click outside the card closes it.
Item {
  id: root

  property var shell: null
  property var manifest: null

  property bool opened: false
  property bool loaded: false
  property var report: Model.parseReport("")
  readonly property var rows: Model.rows(report)
  readonly property var headings: ({
    finished: Commons.I18n.t("dawnReport.finished"),
    failed: Commons.I18n.t("dawnReport.failed"),
    running: Commons.I18n.t("dawnReport.running"),
    stale: Commons.I18n.t("dawnReport.stale"),
    waits: Commons.I18n.t("dawnReport.waits")
  })

  property color background: Commons.Color.menu.background
  property color foreground: Commons.Color.menu.text
  property color border: Commons.Color.menu.border
  property var borderSpec: Border.surfaceSpec("menu", "border", border, Math.max(1, Style.space(2)))
  property color scrim: Commons.Color.menu.scrim
  readonly property int cornerRadius: Style.cornerRadius
  property string fontFamily: Style.font.menuFamily
  property int contentMargin: Style.spacing.panelPadding
  property int contentSpacing: Style.spacing.md
  property int headerHeight: Math.max(Style.space(34), Style.font.title + Style.spacing.controlPaddingY * 2)
  property int cardWidth: Math.min(Style.space(560), panel.width - Style.gapsOut * 2)
  property int cardHeight: Math.min(Style.space(480), panel.height - Style.gapsOut * 2)

  function open(payloadJson) {
    root.opened = true
    root.loaded = false
    root.refresh()
    Qt.callLater(function() { keyCatcher.forceActiveFocus() })
  }

  function refresh() {
    if (!reportProc.running) reportProc.running = true
  }

  function close() {
    root.opened = false
  }

  function dismiss() {
    root.opened = false
    if (root.shell && typeof root.shell.hide === "function")
      root.shell.hide((root.manifest && root.manifest.id) || "omarchy.dawn-report")
  }

  function toggle() {
    if (root.opened) root.dismiss()
    else root.open("{}")
  }

  Process {
    id: reportProc
    command: ["omarchy-night-shift", "report", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        root.report = Model.parseReport(text)
        root.loaded = true
      }
    }
  }

  OverlayWindow {
    id: panel
    shown: root.opened
    WlrLayershell.namespace: "omarchy-dawn-report"

    Rectangle {
      anchors.fill: parent
      color: root.scrim
    }

    MouseArea {
      anchors.fill: parent
      onClicked: root.dismiss()
    }

    BorderSurface {
      id: card
      width: root.cardWidth
      height: root.cardHeight
      radius: root.cornerRadius
      anchors.centerIn: parent
      color: root.background
      borderSpec: root.borderSpec
      padding: root.contentMargin

      MouseArea { anchors.fill: parent; onClicked: {} }

      Item {
        id: keyCatcher
        anchors.fill: parent
        focus: true

        Keys.priority: Keys.BeforeItem
        Keys.onPressed: function(event) {
          if (event.key === Qt.Key_Escape || event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            root.dismiss()
            event.accepted = true
          }
        }
      }

      Column {
        anchors.fill: parent
        anchors.topMargin: card.contentTopInset
        anchors.rightMargin: card.contentRightInset
        anchors.bottomMargin: card.contentBottomInset
        anchors.leftMargin: card.contentLeftInset
        spacing: root.contentSpacing

        Text {
          width: parent.width
          height: root.headerHeight
          verticalAlignment: Text.AlignVCenter
          textFormat: Text.PlainText
          text: Commons.I18n.t("dawnReport.title")
          color: root.foreground
          font.family: root.fontFamily
          font.pixelSize: Style.font.heading
          elide: Text.ElideRight
        }

        ListView {
          id: list
          width: parent.width
          height: parent.height - root.headerHeight - root.contentSpacing
          model: root.rows
          clip: true
          spacing: Style.space(4)
          boundsBehavior: Flickable.StopAtBounds

          delegate: Text {
            required property var modelData

            width: list.width
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            text: modelData.kind === "heading"
              ? root.headings[modelData.key] + " (" + modelData.count + ")"
              : "• " + modelData.text
            color: root.foreground
            opacity: modelData.kind === "heading" ? 1 : 0.85
            topPadding: modelData.kind === "heading" ? Style.space(8) : 0
            font.family: root.fontFamily
            font.pixelSize: modelData.kind === "heading" ? Style.font.title : Style.font.body
            font.bold: modelData.kind === "heading"
          }
        }
      }

      Text {
        anchors.centerIn: parent
        visible: root.loaded && root.rows.length === 0
        textFormat: Text.PlainText
        text: Commons.I18n.t("dawnReport.nothing")
        color: root.foreground
        opacity: 0.7
        font.family: root.fontFamily
        font.pixelSize: Style.font.title
      }
    }
  }
}
