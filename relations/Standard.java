import javax.xml.xpath.*;
import javax.xml.parsers.*;
import java.nio.file.*;
import java.util.Base64;

public class Standard {
 public static void main(String[] args) throws Exception {
  XPath x=XPathFactory.newDefaultInstance().newXPath();
  var d=DocumentBuilderFactory.newDefaultInstance().newDocumentBuilder().newDocument();
  for(String s:Files.readAllLines(Path.of("queries"))){
   String expr = new String(Base64.getDecoder().decode(s), java.nio.charset.StandardCharsets.UTF_8);
   System.out.println(x.evaluate(expr,d,XPathConstants.BOOLEAN));
  }
 }
}
