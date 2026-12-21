#!/usr/bin/env python3
"""Zero-dependency GitHub README Tic-Tac-Toe engine (Player ❌ vs Ranux Bot ⭕)."""

import json
import os
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
README_PATH = ROOT / "README.md"
STATE_PATH = Path(__file__).resolve().parent / "tictactoe_state.json"

START_MARKER = "<!-- TICTACTOE:START -->"
END_MARKER = "<!-- TICTACTOE:END -->"

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]


def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {
        "board": [""] * 9,
        "status": "playing",
        "winner": None,
        "last_player": None,
        "stats": {"player_wins": 0, "bot_wins": 0, "draws": 0},
    }


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def check_winner(board: list[str]) -> str | None:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(cell != "" for cell in board):
        return "DRAW"
    return None


def pick_bot_move(board: list[str]) -> int | None:
    empty = [i for i, v in enumerate(board) if v == ""]
    if not empty:
        return None
    # 1. Win if possible
    for idx in empty:
        board[idx] = "O"
        if check_winner(board) == "O":
            board[idx] = ""
            return idx
        board[idx] = ""
    # 2. Block player win
    for idx in empty:
        board[idx] = "X"
        if check_winner(board) == "X":
            board[idx] = ""
            return idx
        board[idx] = ""
    # 3. Take center or corner with a bit of variety so humans can still win
    if 4 in empty and random.random() < 0.75:
        return 4
    corners = [c for c in (0, 2, 6, 8) if c in empty]
    if corners:
        return random.choice(corners)
    return random.choice(empty)


def render_board_markdown(state: dict, repo_full: str) -> str:
    board = state["board"]
    status = state["status"]
    stats = state["stats"]
    last_player = state.get("last_player")

    def cell_md(idx: int) -> str:
        val = board[idx]
        if val == "X":
            return "❌"
        if val == "O":
            return "⭕"
        if status != "playing":
            return "⬜"
        pos = idx + 1
        url = (
            f"https://github.com/{repo_full}/issues/new"
            f"?title=tictactoe:move:{pos}"
            f"&body=Just+click+%22Submit+new+issue%22+to+place+your+%E2%9D%8C+on+square+{pos}!"
        )
        return f"[` {pos} `]({url})"

    if status == "playing":
        status_line = "🟢 **Your turn!** Click any numbered square below to drop **❌** against **Ranux Bot (⭕)**."
    elif state["winner"] == "X":
        status_line = f"🏆 **@{last_player} beat Ranux Bot!** Click **New Game** to play again."
    elif state["winner"] == "O":
        status_line = "🤖 **Ranux Bot wins this round!** Click **New Game** for a rematch."
    else:
        status_line = "🤝 **It's a draw!** Click **New Game** to break the tie."

    reset_url = (
        f"https://github.com/{repo_full}/issues/new"
        "?title=tictactoe:reset"
        "&body=Just+click+%22Submit+new+issue%22+to+start+a+fresh+game!"
    )
    last_txt = f"Last move by **@{last_player}**" if last_player else "Fresh board — be the first to play!"

    lines = [
        START_MARKER,
        f"<p align=\"center\">{status_line}</p>",
        "",
        "<div align=\"center\">",
        "",
        "| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; |",
        "| :---: | :---: | :---: |",
        f"| {cell_md(0)} | {cell_md(1)} | {cell_md(2)} |",
        f"| {cell_md(3)} | {cell_md(4)} | {cell_md(5)} |",
        f"| {cell_md(6)} | {cell_md(7)} | {cell_md(8)} |",
        "",
        f"<sub>{last_txt} · Scoreboard: <b>Humans {stats['player_wins']}</b> · <b>Bot {stats['bot_wins']}</b> · <b>Draws {stats['draws']}</b> · <a href=\"{reset_url}\">🔄 New Game</a></sub>",
        "",
        "</div>",
        END_MARKER,
    ]
    return "\n".join(lines)


def write_output(reply: str) -> None:
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"reply={reply}\n")


def main() -> None:
    title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    player = os.environ.get("PLAYER_LOGIN", "player").strip()
    repo_full = os.environ.get("REPO_FULL", "ransara-devnath-ofc/ransara-devnath-ofc").strip()

    state = load_state()
    reply = ""

    if title == "tictactoe:reset":
        state["board"] = [""] * 9
        state["status"] = "playing"
        state["winner"] = None
        state["last_player"] = player
        reply = f"🔄 Board reset by @{player}! Head back to the profile README to make the first move."
    else:
        m = re.match(r"^tictactoe:move:([1-9])$", title)
        if not m:
            write_output("Invalid command. Click a square directly on the profile README to play!")
            return
        idx = int(m.group(1)) - 1
        if state["status"] != "playing":
            reply = "This round is already finished! Click **🔄 New Game** on the profile README to start a fresh match."
        elif state["board"][idx] != "":
            reply = f"Square {idx + 1} is already taken! Pick an open square on the profile README."
        else:
            state["board"][idx] = "X"
            state["last_player"] = player
            res = check_winner(state["board"])
            if res == "X":
                state["status"] = "finished"
                state["winner"] = "X"
                state["stats"]["player_wins"] += 1
                reply = f"🏆 GG @{player}! You beat Ranux Bot! Check the updated profile README."
            elif res == "DRAW":
                state["status"] = "finished"
                state["winner"] = "DRAW"
                state["stats"]["draws"] += 1
                reply = f"🤝 Close game @{player} — it's a draw! Check the updated profile README."
            else:
                bot_idx = pick_bot_move(state["board"])
                if bot_idx is not None:
                    state["board"][bot_idx] = "O"
                res2 = check_winner(state["board"])
                if res2 == "O":
                    state["status"] = "finished"
                    state["winner"] = "O"
                    state["stats"]["bot_wins"] += 1
                    reply = f"🤖 Ranux Bot played square {bot_idx + 1} and won! Click New Game on the profile README for a rematch."
                elif res2 == "DRAW":
                    state["status"] = "finished"
                    state["winner"] = "DRAW"
                    state["stats"]["draws"] += 1
                    reply = f"🤝 Ranux Bot played square {bot_idx + 1} — it's a draw! Check the profile README."
                else:
                    reply = f"🎮 Nice move @{player}! You played square {idx + 1}, and Ranux Bot countered on square {bot_idx + 1}. Check the profile README!"

    save_state(state)

    readme = README_PATH.read_text(encoding="utf-8")
    new_block = render_board_markdown(state, repo_full)
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if pattern.search(readme):
        updated = pattern.sub(new_block, readme, count=1)
        README_PATH.write_text(updated, encoding="utf-8")

    write_output(reply)


if __name__ == "__main__":
    main()
