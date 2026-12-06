return {
  "stevearc/conform.nvim",
  opts = {
    formatters_by_ft = {
      -- `swift` = the official apple/swift-format via `swift format`
      -- (Swift 6+ toolchain; same engine Xcode's Editor > Format uses)
      swift = { "swift" },
    },
  },
}
