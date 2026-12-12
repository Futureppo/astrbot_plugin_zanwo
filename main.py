import asyncio
import logging
import random
import re
from datetime import datetime
from typing import Optional
from aiocqhttp import CQHttp
import aiocqhttp
from astrbot.api.event import filter
from astrbot.api.star import Context, Star, register
from astrbot.core.config.astrbot_config import AstrBotConfig
import astrbot.api.message_components as Comp
from astrbot.core.platform.sources.aiocqhttp.aiocqhttp_message_event import (
    AiocqhttpMessageEvent,
)
from astrbot.core.star.filter.permission import PermissionType

logger = logging.getLogger(__name__)

# 点赞成功回复
success_responses = [
    "👍{total_likes}",
    "赞了赞了",
    "点赞成功！",
    "给{username}点了{total_likes}个赞",
    "赞送出去啦！一共{total_likes}个哦！",
    "为{username}点赞成功！总共{total_likes}个！",
    "点了{total_likes}个，快查收吧！",
    "赞已送达，请注意查收~ 一共{total_likes}个！",
    "给{username}点了{total_likes}个赞，记得回赞哟！",
    "赞了{total_likes}次，看看收到没？",
    "点了{total_likes}赞，没收到可能是我被风控了",
]

# 点赞数到达上限回复
limit_responses = [
    "今天给{username}的赞已达上限",
    "赞了那么多还不够吗？",
    "{username}别太贪心哟~",
    "今天赞过啦！",
    "今天已经赞过啦~",
    "已经赞过啦~",
    "还想要赞？不给了！",
    "已经赞过啦，别再点啦！",
]

# 命中黑名单时不作回应（静默），只记日志，避免黑名单用户感知被针对
# 陌生人点赞回复
stranger_responses = [
    "不加好友不赞",
    "我和你有那么熟吗？",
    "你谁呀？",
    "你是我什么人凭啥要我赞你？",
    "不想赞你这个陌生人",
    "我不认识你，不赞！",
    "加我好友了吗就想要我赞你？",
    "滚！",
]


@register(
    "astrbot_plugin_zanwo",
    "Futureppo",
    "发送 赞我 自动点赞",
    "1.1.0",
    "https://github.com/Futureppo/astrbot_plugin_zanwo",
)
class zanwo(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self.success_responses: list[str] = success_responses
        self._auto_like_tasks = set()

        # 群聊白名单
        self.white_list_groups: list[str] = config.get("white_list_groups", [])
        # 订阅点赞的用户ID列表
        self.subscribed_users: list[str] = config.get("subscribed_users", [])
        # 黑名单用户ID列表
        self.black_list_users: list[str] = [
            str(uid) for uid in config.get("black_list_users", [])
        ]
        # 点赞日期
        self.zanwo_date: Optional[str] = config.get("zanwo_date", None)

    def _is_group_allowed(self, event: AiocqhttpMessageEvent) -> bool:
        group_id = event.get_group_id()
        if group_id and self.white_list_groups:
            return str(group_id) in self.white_list_groups
        return True

    def _is_blacklisted(self, user_id) -> bool:
        """判断用户是否在黑名单中"""
        return str(user_id) in self.black_list_users

    def _filter_blacklisted(self, target_ids: list) -> list:
        """剔除黑名单用户，其余原样返回"""
        return [str(uid) for uid in target_ids if not self._is_blacklisted(uid)]

    def _save_black_list(self) -> None:
        self.config["black_list_users"] = list(self.black_list_users)
        self.config.save_config()

    @staticmethod
    def _extract_ids(event: AiocqhttpMessageEvent) -> list:
        """从 @ 或消息中的 QQ 号提取目标用户ID"""
        ids = zanwo.get_ats(event)
        if ids:
            return ids
        return re.findall(r"\d{5,12}", event.message_str or "")

    async def _run_like(
        self, event: AiocqhttpMessageEvent, target_ids: list[str]
    ) -> Optional[str]:
        if not self._is_group_allowed(event):
            return None
        # 黑名单用户不能使用点赞功能，静默忽略
        if self._is_blacklisted(event.get_sender_id()):
            logger.info("黑名单用户 %s 尝试使用点赞功能，已忽略", event.get_sender_id())
            return None
        target_ids = self._filter_blacklisted(target_ids)
        if not target_ids:
            return None
        return await self._like(event.bot, target_ids)

    def _save_zanwo_date(self, date_value: str) -> None:
        self.zanwo_date = date_value
        self.config["zanwo_date"] = date_value
        self.config.save_config()

    async def _trigger_auto_like(self, client: CQHttp):
        today = datetime.now().date().strftime("%Y-%m-%d")
        # 订阅列表里若有人被拉黑，自动点赞时同样跳过
        subscribed_users = self._filter_blacklisted(self.subscribed_users)
        if not subscribed_users or self.zanwo_date == today:
            return
        self._save_zanwo_date(today)
        await self._like(client, subscribed_users)

    def _handle_auto_like_task(self, task: asyncio.Task) -> None:
        self._auto_like_tasks.discard(task)
        try:
            task.result()
        except Exception:
            logger.exception("Auto-like task failed")

    def _schedule_auto_like(self, client: CQHttp) -> None:
        if not self.subscribed_users:
            return
        task = asyncio.create_task(self._trigger_auto_like(client))
        self._auto_like_tasks.add(task)
        task.add_done_callback(self._handle_auto_like_task)

    async def _like(self, client: CQHttp, ids: list[str]) -> str:
        """
        点赞的核心逻辑
        :param client: CQHttp客户端
        :param ids: 用户ID列表
        """
        replys = []
        for id in self._filter_blacklisted(ids):
            total_likes = 0
            username = (await client.get_stranger_info(user_id=int(id))).get(
                "nickname", "未知用户"
            )
            for _ in range(5):
                try:
                    await client.send_like(user_id=int(id), times=10)  # 点赞10次
                    total_likes += 10
                except aiocqhttp.exceptions.ActionFailed as e:
                    error_message = str(e)
                    if "已达" in error_message:
                        error_reply = random.choice(limit_responses)
                    elif "权限" in error_message:
                        error_reply = "你设了权限不许陌生人赞你"
                    else:
                        error_reply = random.choice(stranger_responses)
                    break

            reply = random.choice(self.success_responses) if total_likes > 0 else error_reply

            # 检查 reply 中是否包含占位符，并根据需要进行替换
            if "{username}" in reply:
                reply = reply.replace("{username}", username)
            if "{total_likes}" in reply:
                reply = reply.replace("{total_likes}", str(total_likes))

            replys.append(reply)

        return "\n".join(replys).strip()

    @staticmethod
    def get_ats(event: AiocqhttpMessageEvent) -> list[str]:
        """获取被at者们的id列表"""
        messages = event.get_messages()
        self_id = event.get_self_id()
        return [
            str(seg.qq)
            for seg in messages
            if (isinstance(seg, Comp.At) and str(seg.qq) != self_id)
        ]

    @filter.regex(r"^赞.*")
    async def like_me(self, event: AiocqhttpMessageEvent):
        """给用户点赞"""
        target_ids = []
        if event.message_str == "赞我":
            target_ids.append(event.get_sender_id())
        if not target_ids:
            target_ids = self.get_ats(event)
        result = await self._run_like(event, target_ids)
        if not result:
            return
        yield event.plain_result(result)
        self._schedule_auto_like(event.bot)

    @filter.llm_tool(name="like_qq_profile")
    async def like_qq_profile(self, event: AiocqhttpMessageEvent, target: str = "self"):
        """给 QQ 名片点赞。

        Args:
            target(string): 点赞目标，可填 self、me、我，或明确的 QQ 号。未明确提供时默认给当前发言者点赞。
        """
        normalized_target = target.strip().lower() if target else "self"
        if normalized_target in {"", "self", "me", "我", "自己", "我自己"}:
            target_ids = [event.get_sender_id()]
        elif target.strip().isdigit():
            target_ids = [target.strip()]
        else:
            return "只能给当前发言者点赞，或给明确提供的 QQ 号点赞。"

        result = await self._run_like(event, target_ids)
        if not result:
            return "当前会话不允许使用点赞功能。"
        self._schedule_auto_like(event.bot)
        return result

    @filter.command("订阅点赞")
    async def subscribe_like(self, event: AiocqhttpMessageEvent):
        """订阅点赞"""
        sender_id = event.get_sender_id()
        event.session_id
        if self._is_blacklisted(sender_id):
            logger.info("黑名单用户 %s 尝试订阅点赞，已忽略", sender_id)
            return
        if sender_id in self.subscribed_users:
            yield event.plain_result("你已经订阅点赞了哦~")
            return
        self.subscribed_users.append(sender_id)
        self.config.save_config()
        yield event.plain_result("订阅成功！我将每天自动为你点赞")

    @filter.command("取消订阅点赞")
    async def unsubscribe_like(self, event: AiocqhttpMessageEvent):
        """取消订阅点赞"""
        sender_id = event.get_sender_id()
        if sender_id not in self.subscribed_users:
            yield event.plain_result("你还没有订阅点赞哦~")
            return
        self.subscribed_users.remove(sender_id)
        self.config.save_config()
        yield event.plain_result("已取消订阅！我将不再自动给你点赞")

    @filter.command("订阅点赞列表")
    async def like_list(self, event: AiocqhttpMessageEvent):
        """查看订阅点赞的用户ID列表"""

        if not self.subscribed_users:
            yield event.plain_result("当前没有订阅点赞的用户哦~")
            return
        users_str = "\n".join(self.subscribed_users).strip()
        yield event.plain_result(f"当前订阅点赞的用户ID列表：\n{users_str}")

    @filter.permission_type(PermissionType.ADMIN)
    @filter.command("拉黑点赞", alias={"拉黑赞"})
    async def black_list_add(self, event: AiocqhttpMessageEvent):
        """把用户加入点赞黑名单（可 @ 或直接带 QQ 号，支持多个）"""
        targets = self._extract_ids(event)
        if not targets:
            yield event.plain_result("请 @ 要拉黑的用户，或直接带上 QQ 号")
            return
        added, existed = [], []
        for uid in targets:
            if self._is_blacklisted(uid):
                existed.append(uid)
                continue
            self.black_list_users.append(uid)
            added.append(uid)
            # 顺手清掉订阅，避免每天的自动点赞继续命中
            if uid in self.subscribed_users:
                self.subscribed_users.remove(uid)
        if added:
            self._save_black_list()
            yield event.plain_result(
                f"已拉黑：{'、'.join(added)}\n该用户无法再使用点赞功能，也不会被点赞"
            )
        if existed:
            yield event.plain_result(f"已在黑名单中：{'、'.join(existed)}")

    @filter.permission_type(PermissionType.ADMIN)
    @filter.command("取消拉黑点赞", alias={"解除拉黑点赞"})
    async def black_list_remove(self, event: AiocqhttpMessageEvent):
        """把用户移出点赞黑名单（可 @ 或直接带 QQ 号，支持多个）"""
        targets = self._extract_ids(event)
        if not targets:
            yield event.plain_result("请 @ 要解除拉黑的用户，或直接带上 QQ 号")
            return
        removed, missing = [], []
        for uid in dict.fromkeys(targets):
            if self._is_blacklisted(uid):
                self.black_list_users.remove(uid)
                removed.append(uid)
            else:
                missing.append(uid)
        if removed:
            self._save_black_list()
            yield event.plain_result(f"已解除拉黑：{'、'.join(removed)}")
        if missing:
            yield event.plain_result(f"不在黑名单中：{'、'.join(missing)}")

    @filter.permission_type(PermissionType.ADMIN)
    @filter.command("点赞黑名单", alias={"黑名单列表"})
    async def black_list_show(self, event: AiocqhttpMessageEvent):
        """查看点赞黑名单"""
        if not self.black_list_users:
            yield event.plain_result("当前点赞黑名单为空")
            return
        users_str = "\n".join(self.black_list_users).strip()
        yield event.plain_result(f"当前点赞黑名单（共{len(self.black_list_users)}人）：\n{users_str}")

    @filter.permission_type(PermissionType.ADMIN)
    @filter.command("谁赞了bot", alias={"谁赞了你"})
    async def get_profile_like(self, event: AiocqhttpMessageEvent):
        """获取bot自身点赞列表"""
        client = event.bot
        data = await client.get_profile_like()
        reply = ""
        user_infos = data.get("favoriteInfo", {}).get("userInfos", [])
        for user in user_infos:
            if (
                "nick" in user
                and user["nick"]
                and "count" in user
                and user["count"] > 0
            ):
                reply += f"\n【{user['nick']}】赞了我{user['count']}次"
        if not reply:
            reply = "暂无有效的点赞信息"
        url = await self.text_to_image(reply)
        yield event.image_result(url)
