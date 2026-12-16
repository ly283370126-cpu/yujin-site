/* 《雨烬》粉丝互动数据适配器（本地演示存储 + 预留云端 REST API 切换接口） */

window.YUJIN_API = (function () {
  const CFG = window.YUJIN_CONFIG || { backend: { mode: "local" } };
  const isRemote = CFG.backend && CFG.backend.mode === "api" && Boolean(CFG.backend.apiBase);

  const KEYS = {
    votes: "yujin_fan_votes_v1",
    comments: "yujin_fan_comments_v1",
    likes: "yujin_fan_likes_v1",
    reminders: "yujin_fan_reminders_v1"
  };

  const DEFAULT_COMMENTS = [
    {
      id: "demo-pin-1",
      nick: "S2A 值班室",
      tag: "官方置顶 · 示例",
      text: "欢迎留下你的二刷发现：你觉得白宥默脸颊上的旧伤是怎么来的？卷帘门外的黑影又会是谁？",
      time: "官方引导",
      likes: 0,
      pinned: true,
      local: false
    },
    {
      id: "demo-pin-2",
      nick: "档案整理员",
      tag: "官方置顶 · 示例",
      text: "提示：当前处于本地演示模式，你发布的投票、留言与追更标记仅保存在当前浏览器中，接入云端后端后即可全网粉丝互通。",
      time: "模式说明",
      likes: 0,
      pinned: true,
      local: false
    }
  ];

  function readJSON(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function writeJSON(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch (_) {}
  }

  function nowLabel() {
    const d = new Date();
    const mo = String(d.getMonth() + 1).padStart(2, "0");
    const da = String(d.getDate()).padStart(2, "0");
    const h = String(d.getHours()).padStart(2, "0");
    const m = String(d.getMinutes()).padStart(2, "0");
    return `${mo}-${da} ${h}:${m}`;
  }

  return {
    isRemote,

    /* 投票 */
    async getVotes() {
      if (isRemote) {
        const res = await fetch(`${CFG.backend.apiBase}/votes`);
        return res.json();
      }
      return readJSON(KEYS.votes, {});
    },

    async castVote(pollId, optionId) {
      if (isRemote) {
        const res = await fetch(`${CFG.backend.apiBase}/votes`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pollId, optionId })
        });
        return res.json();
      }
      const state = readJSON(KEYS.votes, {});
      state[pollId] = state[pollId] || { counts: {}, myChoice: null };
      const prev = state[pollId].myChoice;
      if (prev && state[pollId].counts[prev]) {
        state[pollId].counts[prev] = Math.max(0, state[pollId].counts[prev] - 1);
      }
      state[pollId].counts[optionId] = (state[pollId].counts[optionId] || 0) + 1;
      state[pollId].myChoice = optionId;
      writeJSON(KEYS.votes, state);
      return state;
    },

    async resetVote(pollId) {
      if (isRemote) return this.getVotes();
      const state = readJSON(KEYS.votes, {});
      if (state[pollId]) {
        delete state[pollId];
        writeJSON(KEYS.votes, state);
      }
      return state;
    },

    /* 留言板 */
    async getComments() {
      if (isRemote) {
        const res = await fetch(`${CFG.backend.apiBase}/comments`);
        return res.json();
      }
      const userList = readJSON(KEYS.comments, []);
      return [...userList, ...DEFAULT_COMMENTS];
    },

    async addComment({ nick, tag, text }) {
      if (isRemote) {
        const res = await fetch(`${CFG.backend.apiBase}/comments`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ nick, tag, text })
        });
        return res.json();
      }
      const list = readJSON(KEYS.comments, []);
      const entry = {
        id: "c-" + Date.now(),
        nick: nick.trim() || "匿名观众",
        tag: tag || "未淋雨观察员",
        text: text.trim(),
        time: nowLabel(),
        likes: 0,
        pinned: false,
        local: true
      };
      list.unshift(entry);
      writeJSON(KEYS.comments, list.slice(0, 50));
      return [...list, ...DEFAULT_COMMENTS];
    },

    async deleteComment(id) {
      if (isRemote) return this.getComments();
      const list = readJSON(KEYS.comments, []).filter((c) => c.id !== id);
      writeJSON(KEYS.comments, list);
      return [...list, ...DEFAULT_COMMENTS];
    },

    getLikedSet() {
      return new Set(readJSON(KEYS.likes, []));
    },

    toggleLike(id) {
      const likes = new Set(readJSON(KEYS.likes, []));
      const list = readJSON(KEYS.comments, []);
      const added = !likes.has(id);
      if (added) likes.add(id);
      else likes.delete(id);
      writeJSON(KEYS.likes, Array.from(likes));
      const target = list.find((c) => c.id === id);
      if (target) {
        target.likes = Math.max(0, (target.likes || 0) + (added ? 1 : -1));
        writeJSON(KEYS.comments, list);
      }
      return { added, comments: [...list, ...DEFAULT_COMMENTS], likes };
    },

    /* 番外/更新追更提醒标记 */
    getReminders() {
      return new Set(readJSON(KEYS.reminders, []));
    },

    toggleReminder(itemId) {
      const set = new Set(readJSON(KEYS.reminders, []));
      if (set.has(itemId)) set.delete(itemId);
      else set.add(itemId);
      writeJSON(KEYS.reminders, Array.from(set));
      return set;
    }
  };
})();
