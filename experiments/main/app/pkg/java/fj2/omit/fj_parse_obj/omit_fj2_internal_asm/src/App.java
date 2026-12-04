// Parse a JSON object and check its string and integer fields.
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;

public class App {
    public static void main(String[] args) {
        JSONObject object = JSON.parseObject("{\"name\":\"para\",\"n\":7}");
        if (!"para".equals(object.getString("name")) || object.getIntValue("n") != 7) {
            throw new IllegalStateException("Fastjson parse mismatch");
        }
        System.out.println("OK fastjson_parse_object " + object.getString("name"));
    }
}
