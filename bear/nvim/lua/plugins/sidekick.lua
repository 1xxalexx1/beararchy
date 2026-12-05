-- Agents only: no inline/next-edit AI predictions.
return {
  "folke/sidekick.nvim",
  opts = {
    nes = { enabled = false },
    cli = {
      mux = { enabled = true, backend = "tmux" },
      tools = {
        vibe = { cmd = { "vibe" } },
        omp = { cmd = { "omp" } },
      },
    },
  },
  keys = {
    {
      "<leader>ac",
      function()
        require("sidekick.cli").toggle({ name = "claude", focus = true })
      end,
      desc = "Sidekick Claude",
    },
    {
      "<leader>ao",
      function()
        require("sidekick.cli").toggle({ name = "opencode", focus = true })
      end,
      desc = "Sidekick OpenCode",
    },
    {
      "<leader>ax",
      function()
        require("sidekick.cli").toggle({ name = "codex", focus = true })
      end,
      desc = "Sidekick Codex",
    },
    {
      "<leader>av",
      function()
        require("sidekick.cli").toggle({ name = "vibe", focus = true })
      end,
      desc = "Sidekick Mistral Vibe",
    },
    {
      "<leader>ap",
      function()
        require("sidekick.cli").toggle({ name = "omp", focus = true })
      end,
      desc = "Sidekick omp",
    },
  },
}
