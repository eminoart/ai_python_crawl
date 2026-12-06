"""(검증 기록용, 독자 코드 아님) stream-json 기록을 읽기 쉬운 글로.

    python transcript.py agent.jsonl > transcript.txt
첫 줄에 버전·모델·권한 모드, 이어서 에이전트의 글·도구 호출·도구
결과를 차례로, 끝에 걸린 시간·비용·거부된 호출을 적는다.
"""
import json
import sys


def show_input(name, data):
    if name == "Bash":
        return data.get("command", "")
    if name in ("Read", "Write", "Edit"):
        path = data.get("file_path", "")
        if name == "Write":
            return f"{path}\n{data.get('content', '')}"
        if name == "Edit":
            return (f"{path}\n- {data.get('old_string', '')}\n"
                    f"+ {data.get('new_string', '')}")
        return path
    return json.dumps(data, ensure_ascii=False)


def result_text(block):
    content = block.get("content", "")
    if isinstance(content, list):
        content = "\n".join(part.get("text", "") for part in content
                            if part.get("type") == "text")
    mark = " (오류)" if block.get("is_error") else ""
    return mark, content


def main():
    for line in open(sys.argv[1], encoding="utf-8"):
        event = json.loads(line)
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            print(f"[시작] Claude Code {event['claude_code_version']} · "
                  f"모델 {event['model']} · 권한 모드 "
                  f"{event['permissionMode']}")
        elif kind == "assistant":
            for block in event["message"]["content"]:
                if block["type"] == "text":
                    print(f"\n[에이전트]\n{block['text']}")
                elif block["type"] == "tool_use":
                    print(f"\n[도구 호출: {block['name']}]\n"
                          f"{show_input(block['name'], block['input'])}")
        elif kind == "user":
            for block in event["message"].get("content", []):
                if isinstance(block, dict) and \
                        block.get("type") == "tool_result":
                    mark, text = result_text(block)
                    print(f"\n[도구 결과{mark}]\n{text}")
        elif kind == "result":
            print(f"\n[끝] {event.get('subtype')} · "
                  f"{event.get('duration_ms', 0) / 1000:.0f}초 · "
                  f"턴 {event.get('num_turns')} · 비용(추정) "
                  f"${event.get('total_cost_usd', 0):.2f}")
            for denial in event.get("permission_denials", []):
                print(f"  거부됨: {denial['tool_name']} "
                      f"{show_input(denial['tool_name'], denial['tool_input'])}")


if __name__ == "__main__":
    main()
