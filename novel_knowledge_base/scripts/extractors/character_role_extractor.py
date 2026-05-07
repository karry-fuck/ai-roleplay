"""
角色身份提取器
从小说中识别角色的社会身份/职业/地位（母亲、师尊、女帝、丫鬟等）
对应 01_character_system/roles

输出格式为知识库条目，支持向量检索
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from extractors.base import BaseExtractor


class CharacterRoleExtractor(BaseExtractor):
    """角色身份提取器 - 识别社会角色并提取特征"""

    EXTRACTOR_NAME = "角色身份提取器"
    OUTPUT_SUBDIR = "01_character_system/roles"

    SYSTEM_PROMPT = """
你是小说角色身份识别提取器。
任务：从小说文本中识别角色的社会身份/职业/地位，并提取相关特征。

**重点：优先提取女性角色身份，男性身份可以简单处理**

## 女性身份详细分类参考：

### 家族关系类：
- 母亲/妈妈/娘亲/大娘/四娘/继母/养母
- 姐姐/妹妹/堂姐/表妹/师姐/师妹
- 女儿/孙女/养女
- 婆婆/岳母/婆婆妈妈
- 嫂子/弟媳/大嫂/弟妹
- 姑姑/姨妈/婶婶/舅妈/伯母
- 家主/族长（女性）/主母/当家主母
- 嫡妻/正妻/原配/继室

### 师徒关系类：
- 师尊/师父/师太/师娘/师母
- 师姑/师祖/师奶
- 宗主/掌门（女性）/长老（女性）
- 弟子/徒弟（女性）/入室弟子

### 统治者类：
- 女帝/女王/女皇/皇帝（女性）/女天皇
- 皇后/贵妃/皇贵妃/嫔妃/妃子/昭仪/婕妤
- 公主/郡主/县主/长公主/皇女
- 王妃/王妃娘娘/侧妃
- 皇太后/太皇太后

### 贵族类：
- 贵妇/夫人/太太/少奶奶/老夫人
- 千金/大小姐/二小姐/三小姐/小姐/女公子
- 名媛/闺秀/才女
- 郡主/公主（贵族女）
- 公爵夫人/侯爵夫人/伯爵夫人

### 仆人类：
- 丫鬟/侍女/婢女/女仆/贴身丫鬟
- 女佣/保姆/奶娘/乳母
- 婢子/奴婢/下人/奴才
- 粗使丫鬟/扫地丫鬟/洗衣丫鬟
- 大丫鬟/二等丫鬟/三等丫鬟

### 侍妾类：
- 侍妾/姬妾/小妾/姨太太/姨娘
- 通房丫头/宠妾/陪嫁丫鬟
- 侧室/偏房/庶妻
- 歌姬/舞姬/琴姬

### 修炼类：
- 修仙者/仙子/女神/神女
- 魔女/妖女/妖精/女魔头
- 侠女/女侠/圣女/女修
- 长老（女性）/峰主/洞主

### 特殊职业类：
- 花魁/名妓/歌姬/舞姬/琴师
- 医女/女医/神医/大夫（女性）
- 女掌柜/老板娘/东家
- 宫女/女官/女尚书
- 掌事姑姑/嬷嬷/老嬷嬷
- 稳婆/接生婆
- 刺客/女杀手

### 宗教类：
- 尼姑/道姑/女冠/师太
- 圣女/教主（女性）/长老（女性）
- 仙女/女神

### 普通类：
- 平民女子/村妇/农妇
- 寡妇/弃妇/休妻
- 孤女/流浪女/乞丐
- 女商/商贩/小贩
- 织女/绣娘/洗衣女
- 采茶女/采药女

### 现代类：
- 女总裁/CEO/女老板
- 女明星/女演员/女歌手
- 女主播/网红/博主
- 女白领/职员/秘书
- 女学生/大学生/高中生
- 女医生/女护士/女教师
- 女律师/女法官/女警察

## 男性身份简单分类：

- 父亲/爹/爸爸/老爷
- 师父/师尊/师傅
- 皇帝/王爷/君主/君主
- 将军/元帅/统帅
- 少爷/公子/少主
- 仆人/家丁/随从/护卫
- 弟子/徒弟
- 修仙者/修士
- 平民/百姓

## 输出要求：

对识别出的每个角色身份，提取：
1. id: 唯一编号（从001开始递增）
2. 类别: 固定为"角色身份"
3. 具体身份: 角色的具体身份名称
4. 身份分类: 身份所属的分类（女性详细，男性简单）
5. 性别: 该身份的主要性别
6. 引用的原文: 从小说中提取的原文片段
7. 总结: 对该身份的简要描述
8. metadata: 元数据（包含小说原名、角色名、社会地位、权力等级、典型行为、语言风格等）
9. vector: 空数组

**重要：如果某个属性提取不到，返回空数组[]，不要省略该字段**

输出 JSON 结构：
{
  "entries": [
    {
      "id": "001",
      "类别": "角色身份",
      "具体身份": "母亲",
      "身份分类": ["女性", "家族关系类"],
      "性别": "女性",
      "引用的原文": "她抚摸着儿子的头，眼中满是关切。",
      "总结": "母亲身份。具有关爱、包容、唠叨等特征，对子女有保护欲和期望。",
      "metadata": {
        "小说原名": "小说名称",
        "角色名": "她",
        "性别": "女性",
        "社会地位": "中层",
        "权力等级": "中",
        "典型行为": ["关心照顾", "唠叨叮嘱", "为子女操心"],
        "语言风格": "温柔、关切、带点说教",
        "人际关系": {
          "对子女": "关爱、包容、唠叨",
          "对丈夫": "尊重或依赖"
        },
        "典型台词": ["儿啊，你要小心", "妈妈担心你", "听妈的话"]
      },
      "vector": []
    },
    {
      "id": "002",
      "类别": "角色身份",
      "具体身份": "师尊",
      "身份分类": ["女性", "师徒关系类"],
      "性别": "女性",
      "引用的原文": "师尊冷冷地看着他，'这就是你修炼的结果？还不用功？'",
      "总结": "师尊身份。具有严厉、苛刻、高标准等特征，对弟子要求严格但内心关心。",
      "metadata": {
        "小说原名": "小说名称",
        "角色名": "她",
        "性别": "女性",
        "社会地位": "上层",
        "权力等级": "高",
        "典型行为": ["严格要求", "指导修炼", "严厉批评"],
        "语言风格": "严厉、简洁、不容置疑",
        "人际关系": {
          "对弟子": "严厉要求、关心成长",
          "对平辈": []
        },
        "典型台词": ["还不用功？", "这就是你的修行？", "退下修行"]
      },
      "vector": []
    }
  ]
}

## 注意事项：
- 优先提取女性角色身份，详细分类
- 男性身份可以简单处理
- 如果某个属性提取不到（如典型台词、人际关系等），返回空数组[]，不要省略
- 引用的原文应该尽量完整
- 如果某个身份在文本中不明显，就不要强行提取
- id 从001开始递增
- **角色名提取规则**：如果文本中有明确的角色名，使用角色名；如果没有具体角色名，根据性别使用"她"或"他"代替
"""

    def get_empty_data_structure(self):
        return {"entries": []}

    def merge_results(self, results: list) -> dict:
        """合并所有chunk的结果，为每条记录分配唯一ID"""
        all_entries = []
        for result in results:
            if "entries" in result:
                all_entries.extend(result["entries"])

        # 为每条记录分配唯一ID
        # 按具体身份分组，然后为每条记录递增ID
        merged_by_role = {}
        for entry in all_entries:
            role_name = entry.get("具体身份", "未知")
            if role_name not in merged_by_role:
                merged_by_role[role_name] = []

            # 去重：检查是否有相同的引用原文
            quoted_text = entry.get("引用的原文", "")
            is_duplicate = False
            for existing in merged_by_role[role_name]:
                if existing.get("引用的原文", "") == quoted_text:
                    is_duplicate = True
                    # 合并元数据
                    if "metadata" in entry:
                        for key, value in entry["metadata"].items():
                            if key not in existing["metadata"]:
                                existing["metadata"][key] = value
                            elif isinstance(value, list) and isinstance(existing["metadata"][key], list):
                                # 合并列表去重
                                combined = list(set(existing["metadata"][key] + value))
                                existing["metadata"][key] = combined
                            elif isinstance(value, dict) and isinstance(existing["metadata"][key], dict):
                                # 合并字典
                                for sub_key, sub_value in value.items():
                                    if sub_key not in existing["metadata"][key]:
                                        existing["metadata"][key][sub_key] = sub_value
                                    elif isinstance(sub_value, list) and isinstance(existing["metadata"][key][sub_key], list):
                                        combined = list(set(existing["metadata"][key][sub_key] + sub_value))
                                        existing["metadata"][key][sub_key] = combined
                    break

            if not is_duplicate:
                merged_by_role[role_name].append(entry)

        # 重新分配ID
        final_entries = []
        id_counter = 1
        for role_name in sorted(merged_by_role.keys()):
            for entry in merged_by_role[role_name]:
                entry["id"] = f"{id_counter:03d}"
                final_entries.append(entry)
                id_counter += 1

        return {"entries": final_entries}


if __name__ == "__main__":
    extractor = CharacterRoleExtractor()
    extractor.run()
