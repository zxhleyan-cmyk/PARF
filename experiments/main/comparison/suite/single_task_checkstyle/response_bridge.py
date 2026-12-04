"""Transport adapter only: Responses input/SSE <-> vLLM Chat Completions.

No inference, answer correction, tool execution, or task knowledge lives here.
Unsupported content is rejected instead of silently removed.
"""
import json
import time
import uuid

def text_content(content):
    if isinstance(content, str):
        return content
    if any(c.get("type") not in {"input_text", "output_text"} for c in content):
        raise ValueError("Only text content supported in local pilot")
    return "\n".join(c["text"] for c in content)

def to_chat(body):
    messages = []
    if body.get("previous_response_id"):
        raise ValueError("Stateful Responses unsupported; send full history")
    if body.get("instructions"):
        messages.append({"role": "system", "content": body["instructions"]})
    for item in body["input"]:
        typ = item.get("type", "message")
        if typ == "message":
            messages.append({"role": "system" if item["role"] == "developer" else item["role"],
                             "content": text_content(item["content"])})
        elif typ == "function_call":
            call = {"id": item["call_id"], "type": "function",
                    "function": {"name": item["name"], "arguments": item["arguments"]}}
            if messages and messages[-1]["role"] == "assistant" and "tool_calls" in messages[-1]:
                messages[-1]["tool_calls"].append(call)
            else:
                messages.append({"role": "assistant", "content": None, "tool_calls": [call]})
        elif typ == "function_call_output":
            messages.append({"role": "tool", "tool_call_id": item["call_id"], "content": text_content(item["output"])})
        else:
            raise ValueError("Unsupported input type: " + typ)
    functions = []
    for tool in body.get("tools", []):
        if tool["type"] != "function":
            raise ValueError("Unsupported tool type: " + tool["type"])
        functions.append({"type": "function", "function": {k: tool[k] for k in ("name", "description", "parameters") if k in tool}})
    return {"model": body["model"], "messages": messages, "tools": functions,
            "tool_choice": "auto" if functions else "none", "parallel_tool_calls": False,
            "max_tokens": body["max_output_tokens"], "temperature": body["temperature"], "stream": False}

def response_events(result):
    choice = result["choices"][0]
    message = choice["message"]
    output = []
    for call in message.get("tool_calls") or []:
        output.append({"id": "fc_" + uuid.uuid4().hex, "type": "function_call", "status": "completed",
            "call_id": call["id"], "name": call["function"]["name"], "arguments": call["function"]["arguments"]})
    if message.get("content"):
        output.append({"id": "msg_" + uuid.uuid4().hex, "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": message["content"], "annotations": []}]})
    usage = result.get("usage", {})
    response = {"id": "resp_" + uuid.uuid4().hex, "object": "response", "created_at": int(time.time()),
                "status": "completed" if choice["finish_reason"] != "length" else "incomplete", "output": output,
                "model": result["model"], "usage": {"input_tokens": usage.get("prompt_tokens", 0),
                "output_tokens": usage.get("completion_tokens", 0), "total_tokens": usage.get("total_tokens", 0)}}
    events = [{"type": "response.created", "response": dict(response, output=[], status="in_progress")}]
    for i, item in enumerate(output):
        events.append({"type": "response.output_item.added", "output_index": i,
                       "item": dict(item, arguments="") if item["type"] == "function_call" else dict(item, content=[])})
        if item["type"] == "function_call":
            events.append({"type": "response.function_call_arguments.delta", "item_id": item["id"],
                           "output_index": i, "delta": item["arguments"]})
        else:
            events.append({"type": "response.output_text.delta", "item_id": item["id"], "output_index": i,
                           "content_index": 0, "delta": item["content"][0]["text"]})
        events.append({"type": "response.output_item.done", "output_index": i, "item": item})
    if response["status"] == "incomplete":
        response["incomplete_details"] = {"reason":"max_output_tokens"}
    events.append({"type": "response.completed" if response["status"] == "completed" else "response.incomplete", "response": response})
    return "".join("event: " + e["type"] + "\ndata: " + json.dumps(dict(e, sequence_number=i)) + "\n\n" for i,e in enumerate(events)).encode()
