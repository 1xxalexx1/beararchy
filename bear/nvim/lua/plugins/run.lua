-- Quick command running. <leader>o* :
--   or  pick a task (Makefile targets, *.sh in cwd or next to the file)
--   oc  type any command; history is remembered, so long ones are one pick away
--   ol  re-run the last task
--   ot  toggle the task list / output
-- Compiler errors land in quickfix (]q / [q).
local hist_file = vim.fn.stdpath("data") .. "/run-history.json"
local efm = "%f:%l:%c: %t%*[^:]: %m,%f:%l: %t%*[^:]: %m"

local function load_hist()
  local f = io.open(hist_file)
  if not f then
    return {}
  end
  local ok, t = pcall(vim.json.decode, f:read("*a"))
  f:close()
  return ok and t or {}
end

local function save_hist(cmd)
  local h = vim.tbl_filter(function(c)
    return c ~= cmd
  end, load_hist())
  table.insert(h, 1, cmd)
  for i = #h, 51, -1 do
    h[i] = nil
  end
  local f = io.open(hist_file, "w")
  if f then
    f:write(vim.json.encode(h))
    f:close()
  end
end

local function run_shell(cmd)
  save_hist(cmd)
  local task = require("overseer").new_task({
    name = cmd,
    cmd = cmd, -- a string runs through the shell, so pipes and && work
    cwd = vim.fn.getcwd(),
    components = { { "on_output_quickfix", open = false, errorformat = efm }, "default" },
  })
  task:start()
  require("overseer").open({ enter = false })
end

local function prompt()
  local items = load_hist()
  table.insert(items, 1, "[ new command ]")
  vim.ui.select(items, { prompt = "Run" }, function(choice)
    if not choice then
      return
    end
    if choice ~= items[1] then
      return run_shell(choice)
    end
    vim.ui.input({ prompt = "$ " }, function(cmd)
      if cmd and cmd ~= "" then
        run_shell(cmd)
      end
    end)
  end)
end

return {
  "stevearc/overseer.nvim",
  cmd = { "OverseerRun", "OverseerToggle", "OverseerOpen" },
  keys = {
    { "<leader>or", "<cmd>OverseerRun<cr>", desc = "Run task" },
    { "<leader>oc", prompt, desc = "Run command (history)" },
    { "<leader>ot", "<cmd>OverseerToggle<cr>", desc = "Task list" },
    {
      "<leader>ol",
      function()
        local tasks = require("overseer").list_tasks({ recent_first = true })
        if tasks[1] then
          require("overseer").run_action(tasks[1], "restart")
        else
          vim.notify("No task to re-run")
        end
      end,
      desc = "Re-run last task",
    },
  },
  opts = {
    templates = { "builtin", "local_scripts" },
    task_list = { direction = "bottom", min_height = 12 },
  },
  config = function(_, opts)
    local overseer = require("overseer")
    overseer.setup(opts)
    -- every *.sh next to the current file or in the cwd becomes a task
    overseer.register_template({
      name = "local_scripts",
      generator = function(search, cb)
        local out, seen = {}, {}
        for _, dir in ipairs({ search.dir, vim.fn.getcwd() }) do
          for _, path in ipairs(vim.fn.glob(dir .. "/*.sh", false, true)) do
            if not seen[path] then
              seen[path] = true
              table.insert(out, {
                name = "sh " .. vim.fn.fnamemodify(path, ":t"),
                builder = function()
                  return {
                    cmd = { "bash", path },
                    cwd = dir,
                    components = { { "on_output_quickfix", open = false, errorformat = efm }, "default" },
                  }
                end,
              })
            end
          end
        end
        cb(out)
      end,
    })
  end,
}
