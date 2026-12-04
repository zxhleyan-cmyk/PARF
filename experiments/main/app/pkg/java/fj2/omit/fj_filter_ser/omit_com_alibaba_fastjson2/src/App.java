// Serialize a map with a name filter and check the field prefix.
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.filter.NameFilter;
import java.util.LinkedHashMap;
import java.util.Map;

public class App {
    public static void main(String[] args) {
        Map<String, Object> map = new LinkedHashMap<>();
        map.put("name", "para");
        NameFilter filter = (object, name, value) -> "x_" + name;
        String text = JSON.toJSONString(map, filter);
        if (!text.contains("x_name")) {
            throw new IllegalStateException("Fastjson filter mismatch: " + text);
        }
        System.out.println("OK fastjson_filter_serialize " + text);
    }
}
