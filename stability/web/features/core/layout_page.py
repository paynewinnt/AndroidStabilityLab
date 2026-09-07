from __future__ import annotations

import re
from html import escape
from typing import Mapping

from ...template_renderer import render_portal_template


class LayoutPageMixin:
    def _render_error(self, route: str, message: str) -> str:
        return self._layout(
            "页面渲染失败",
            "当前页面在读取服务层数据时发生错误。",
            self._notice(f"{escape(route)}: {escape(message)}", tone="danger"),
        )

    def _layout(
        self,
        page_title: str,
        subtitle: str,
        body_html: str,
        *,
        top_right_html: str | None = None,
        help_modal_sections: Mapping[str, str]
        | tuple[list[tuple[str, str]], Mapping[str, str]]
        | None = None,
        help_buttons: list[tuple[str, str]] | None = None,
    ) -> str:
        del subtitle, top_right_html, help_modal_sections, help_buttons
        return render_portal_template(
            "layout.html",
            title=f"{page_title} | {self._title}",
            page_title=page_title,
            page_key=self._page_key(page_title),
            sidebar_nav=self._sidebar_nav(page_title),
            body_html=body_html,
            file_preview_modal=self._file_preview_modal(),
            asset_version="20260720-1",
        )

    @staticmethod
    def _page_key(page_title: str) -> str:
        known_pages = {
            "Web 首页": "home",
            "首页": "home",
            "平台说明": "about",
            "诊断中心": "doctor",
            "设备池": "devices",
            "快捷 ADB": "quick-adb",
            "任务大厅": "tasks",
            "Run 列表": "runs",
            "长稳模板": "long-run",
            "巡检状态": "runner",
            "性能采样": "performance",
            "产物中心": "artifacts",
            "问题中心": "issues",
            "集成 Outbox": "outbox",
            "Golden Suite": "goldens",
            "准入中心": "admission",
            "规则中心": "rules",
            "接口中心": "api",
            "JSON API": "api",
        }
        if page_title in known_pages:
            return known_pages[page_title]
        page_key = re.sub(r"[^a-z0-9]+", "-", page_title.lower()).strip("-")
        return page_key or "portal"

    @staticmethod
    def _file_preview_modal() -> str:
        return (
            "<div id='file-preview-modal' class='file-preview-modal' aria-hidden='true'>"
            "<div class='file-preview-backdrop' data-file-preview-close='1'></div>"
            "<div class='file-preview-dialog' role='dialog' aria-modal='true' aria-labelledby='file-preview-title'>"
            "<div class='file-preview-header'>"
            "<div class='file-preview-heading'>"
            "<h3 id='file-preview-title'>文件预览</h3>"
            "<div id='file-preview-path' class='file-preview-path mono'></div>"
            "</div>"
            "<button type='button' class='file-preview-close icon-button' data-file-preview-close='1' "
            "aria-label='关闭文件预览' title='关闭'><i data-lucide='x' aria-hidden='true'></i></button>"
            "</div>"
            "<iframe id='file-preview-frame' name='file-preview-frame' class='file-preview-frame' title='文件预览'></iframe>"
            "</div>"
            "</div>"
        )

    def _help_card(
        self,
        title: str,
        content_lines: list[str],
        *,
        code: list[str] | None = None,
        links: list[tuple[str, str]] | None = None,
        meta: str | None = None,
    ) -> str:
        rows = "".join(f"<div>{escape(str(line))}</div>" for line in content_lines)
        if links:
            rows += "".join(
                f"<div>{self._route_link(label, path)}</div>" for label, path in links
            )
        if code:
            rows += "<pre class='mono'>" + escape("\n".join(code)) + "</pre>"
        if meta:
            rows += f"<div class='meta'>{escape(meta)}</div>"
        return f"<article class='card stack'><h3>{escape(title)}</h3>{rows}</article>"

    def _help_default_sections(self, page_title: str) -> dict[str, str]:
        title = page_title.lower()
        if "performance" in title:
            return {}
        links = [("首页", "/"), ("任务大厅", "/tasks"), ("性能采样", "/performance")]
        link_text = [("问题中心", "/issues")]
        if "任务" in page_title and "任务大厅" in page_title:
            links = [
                ("任务定义", "/tasks"),
                ("Run 列表", "/runs"),
                ("性能采样", "/performance"),
            ]
            link_text = [("问题定位", "/issues"), ("准入中心", "/admission")]
        elif "run" in title and "详情" in title:
            links = [
                ("Run 列表", "/runs"),
                ("看 monitoring JSON", "/performance"),
                ("回首页", "/"),
            ]
            link_text = [("执行实例", "/tasks"), ("trace", "/performance")]
        elif "产物" in page_title:
            links = [
                ("产物中心", "/artifacts"),
                ("Run 列表", "/runs"),
                ("性能采样", "/performance"),
            ]
            link_text = [("Run 详情", "/tasks")]
        elif "json api" in title or "接口" in page_title:
            links = [
                ("首页 JSON", "/api/home"),
                ("性能 JSON", "/api/performance"),
                ("任务 JSON", "/api/tasks"),
            ]
            link_text = [("接口说明", "/json-api")]
        elif "问题" in page_title:
            links = [
                ("未处理", "/issues"),
                ("按状态筛选", "/issues?state=processing"),
                ("问题详情", "/issues"),
            ]
            link_text = [("认领协作", "/issues")]
        elif "巡检" in page_title or "runner" in title:
            links = [("巡检总览", "/runner"), ("任务大厅", "/tasks"), ("首页", "/")]
            link_text = [("本地日志", "/runner")]
        elif "golden" in title:
            links = [
                ("Golden Suite", "/goldens"),
                ("Diff", "/goldens/diff"),
                ("运行中任务", "/tasks"),
            ]
            link_text = [("样本定位", "/goldens")]
        elif "准入" in page_title:
            links = [
                ("准入总览", "/admission"),
                ("准入详情", "/admission"),
                ("Run 详情", "/tasks"),
            ]
            link_text = [("latest audit", "/admission")]
        return {
            "help-quickstart": self._help_card(
                "1. 快速上手",
                [
                    "先确认当前页面字段是否已加载出来。",
                    "默认先看上方关键指标卡，确认本页有无异常状态。",
                ],
                links=links,
                meta="先看结果面，再决定是否下钻。",
            ),
            "help-sampling": self._help_card(
                "2. 怎么采样",
                [
                    "关注本页已展示的最新数据源、最新时间戳和关键计数。",
                    "如需更细节，请使用左侧菜单切换到对应数据页再继续。",
                ],
                links=link_text,
                meta="本页仅做入口与汇总，不替代任务内核。",
            ),
            "help-analysis": self._help_card(
                "3. 怎么分析",
                [
                    "确认异常后，用页面上的 API 链接继续打开原始 JSON。",
                    "必要时回到任务大厅/Run 详情对同一 run 做实例级检查。",
                ],
            ),
        }
