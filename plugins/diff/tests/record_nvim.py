#!/usr/bin/env python3
"""Record what `nvim -d` makes of pairs of texts, for t_diff_lines.m31.

    python3 record_nvim.py plugins/diff/tests/nvim_diff.txt     the pairs of CASES
    python3 record_nvim.py OUT --random 200 [--seed 7]          random pairs, to look for differences

A record is lines of `key value`; the lines of a text are joined with `|`, rows count from 0:

    case NAME            begins a pair; `option VALUE` is 'diffopt', `left` and `right` are the texts
    left.marks S         one character a line: `=` equal, `~` changed, `+` only here
    left.fill N N ...    the filler lines above each line, and below the last one
    left.text A:B ...    the changed bytes of each `~` line, in order (B not included)
    left.next / .prev    the rows `]c` from the first line and `[c` from the last one go through
    left.do ROW TEXT     the left text after `do` on that row; left.dp ROW TEXT: the right text after `dp`
    left.get A:B TEXT    the left text after `:A,Bdiffget`; left.put: the right text after `:A,Bdiffput`
"""
import concurrent.futures
import os
import random
import subprocess
import sys
import tempfile

DEFAULT = "internal,filler,closeoff,linematch:40"
C_OLD = "int main(void) {|    int total = 0;|    for (int i = 0; i < 10; i++) {|        total += i;|    }|    return total;|}"
C_NEW = ("#include <stdio.h>||int main(void) {|    int sum = 0;|    for (int i = 0; i < 20; i++) {|        if (i % 2) {|"
         "            sum += i;|        }|    }|    printf(\"%d\\n\", sum);|    return 0;|}")
MANY = "|".join("row %d" % i for i in range(60))
CASES = [
    ("one changed line", DEFAULT, "a|b|c", "a|B|c"),
    ("lines added in the middle", DEFAULT, "a|b|c", "a|x|y|b|c"),
    ("lines gone at the start", DEFAULT, "x|y|a|b", "a|b"),
    ("lines added at the end", DEFAULT, "a|b", "a|b|c|d"),
    ("an empty text", DEFAULT, "", "a|b"),
    ("a program", DEFAULT, C_OLD, C_NEW),
    ("repeated lines slide", DEFAULT, "{|a|}|{|b|}|{|c|}", "{|a|}|{|b|}|{|x|}|{|c|}"),
    ("a block matched line by line", DEFAULT, "start|alpha one|beta two|gamma three|end",
     "start|new line|alpha 1|other|gamma three!|last words|end"),
    ("wide characters", DEFAULT, "héllo wörld|same|日本語", "hèllo wörld|same|日本文"),
    ("without linematch", "internal,filler", "s|alpha one|beta two|e", "s|x|alpha 1|beta 2|y|e"),
    ("case and blanks do not count", "internal,filler,icase,iwhite", "One  two|three|x", "one two  |Three four|y"),
    ("a long gap", DEFAULT, "row 0|row 59", MANY),
]
LUA = r"""
local out = {}
local function put(key, value) out[#out + 1] = key .. ' ' .. value end
local function text(buf) return table.concat(vim.api.nvim_buf_get_lines(buf, 0, -1, false), '|') end
local wins = vim.api.nvim_tabpage_list_wins(0)
local bufs = { vim.api.nvim_win_get_buf(wins[1]), vim.api.nvim_win_get_buf(wins[2]) }
local names = { 'left', 'right' }
-- asking for the filler is what matches the lines of a block (nvim does it when it draws)
local function settle()
  vim.cmd('diffupdate')
  for side = 1, 2 do
    vim.api.nvim_win_call(wins[side], function()
      for row = 1, vim.fn.line('$') + 1 do vim.fn.diff_filler(row) end
    end)
  end
end
local function at(side, row, run)
  vim.api.nvim_set_current_win(wins[side])
  vim.api.nvim_win_set_cursor(wins[side], { row, 0 })
  return run()
end
local function hl(id) return vim.fn.synIDattr(id, 'name') end
settle()
if vim.env.DIFF_TRY then
  -- one command, in an nvim of its own: what an earlier one left behind would show in the next
  local side, row, target, command = vim.env.DIFF_TRY:match('^(%d) (%d+) (%d) (.*)$')
  at(tonumber(side), tonumber(row), function() pcall(vim.cmd, 'silent! ' .. command) end)
  put('text', text(bufs[tonumber(target)]))
else
for side = 1, 2 do
  vim.api.nvim_set_current_win(wins[side])
  local marks, fill, spans = {}, {}, {}
  local last = vim.fn.line('$')
  for row = 1, last + 1 do
    fill[row] = vim.fn.diff_filler(row)
    if row <= last then
      local line = vim.fn.getline(row)
      local name = hl(vim.fn.diff_hlID(row, 1))
      if name == 'DiffAdd' then marks[row] = '+'
      elseif name == '' then marks[row] = '='
      else
        marks[row] = '~'
        local from, stop = -1, -1
        for col = 1, #line do
          if hl(vim.fn.diff_hlID(row, col)) == 'DiffText' then
            if from < 0 then from = col - 1 end
            stop = col
          end
        end
        spans[#spans + 1] = from .. ':' .. stop
      end
    end
  end
  put(names[side] .. '.marks', table.concat(marks))
  put(names[side] .. '.fill', table.concat(fill, ' '))
  put(names[side] .. '.text', table.concat(spans, ' '))
  for _, way in ipairs({ { 'next', ']c', 1 }, { 'prev', '[c', last } }) do
    vim.api.nvim_win_set_cursor(0, { way[3], 0 })
    local rows = {}
    while #rows < 500 do
      local before = vim.fn.line('.')
      pcall(vim.cmd, 'silent! normal! ' .. way[2])
      if vim.fn.line('.') == before then break end
      rows[#rows + 1] = vim.fn.line('.') - 1
    end
    put(names[side] .. '.' .. way[1], table.concat(rows, ' '))
  end
end
end
local handle = io.open(vim.env.DIFF_OUT, 'w')
handle:write(table.concat(out, '\n') .. '\n')
handle:close()
vim.cmd('qall!')
"""


def ask(name, option, left, right, attempt=None):
    with tempfile.TemporaryDirectory() as directory:
        paths = [os.path.join(directory, side) for side in ("left", "right", "ask.lua", "out")]
        for path, body in zip(paths, (left.replace("|", "\n") + "\n" if left else "", right.replace("|", "\n") + "\n" if right else "", LUA)):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(body)
        env = dict(os.environ, DIFF_OUT=paths[3])
        if attempt:
            env["DIFF_TRY"] = attempt
        subprocess.run(["nvim", "--clean", "--headless", "-n", "--cmd", "set diffopt=" + option, "-d", paths[0], paths[1], "-c", "luafile " + paths[2]],
                       check=True, timeout=20, env=env, stdin=subprocess.DEVNULL, capture_output=True)
        with open(paths[3], encoding="utf-8") as handle:
            return handle.read()


def record(name, option, left, right):
    tries = []
    for side, body in ((1, left), (2, right)):
        last = body.count("|") + 1
        for row in range(1, last + 1, max(1, last // 12)):
            stop = min(last, row + 1)
            for key, label, target, command in (
                    ("do", "%d" % (row - 1), side, "normal! do"), ("dp", "%d" % (row - 1), 3 - side, "normal! dp"),
                    ("get", "%d:%d" % (row - 1, stop - 1), side, "%d,%ddiffget" % (row, stop)),
                    ("put", "%d:%d" % (row - 1, stop - 1), 3 - side, "%d,%ddiffput" % (row, stop))):
                tries.append(("%s.%s %s " % (("left", "right")[side - 1], key, label), "%d %d %d %s" % (side, row, target, command)))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda one: one[0] + ask(name, option, left, right, one[1])[len("text "):], tries))
    return "case %s\noption %s\nleft %s\nright %s\n" % (name, option, left, right) + ask(name, option, left, right) + "".join(answers)


def random_pair(rng):
    words = ["alpha", "beta", "gamma", "x = 1", "return", "{", "}", "", "if (a)", "value + 2"]
    left = [rng.choice(words) + rng.choice(["", "", " " + rng.choice(words)]) for _ in range(rng.randint(1, 16))]
    right = []
    for line in left:
        dice = rng.random()
        if dice < 0.15:
            continue
        if dice < 0.35:
            line = line[:len(line) // 2] + rng.choice(["Z", "yy", ""]) + line[len(line) // 2 + 1:]
        right.append(line)
        if rng.random() < 0.2:
            right += [rng.choice(words) for _ in range(rng.randint(1, 3))]
    return "|".join(left), "|".join(right)


def main():
    argv = sys.argv[1:]
    cases = CASES
    if "--random" in argv:
        seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
        rng = random.Random(seed)
        options = [DEFAULT, DEFAULT, "internal,filler", "internal,filler,iwhite,linematch:40", "internal,filler,indent-heuristic"]
        cases = [("random %d" % i, rng.choice(options)) + random_pair(rng) for i in range(int(argv[argv.index("--random") + 1]))]
    with open(argv[0], "w", encoding="utf-8") as out:
        for case in cases:
            try:
                out.write(record(*case))
            except subprocess.TimeoutExpired:
                print("no answer for", case[0])


main()
