import java.nio.file.*;
import java.io.*;
import java.util.*;
import javax.tools.*;
class Build {
 static JavaCompiler compiler=ToolProvider.getSystemJavaCompiler();
 static String jars,src;
 static boolean build(String dest,String cls,List<String> paths,boolean sources)throws Exception{
   Files.createDirectories(Path.of(dest));
   List<String> a=new ArrayList<>(Arrays.asList("-g:lines,source","-nowarn","-proc:none","-Xlint:none","--release","8","-encoding","UTF-8","-classpath",cls+":"+jars,"-d",dest,"-sourcepath",sources?src:"none"));
   a.addAll(paths);
   ByteArrayOutputStream e=new ByteArrayOutputStream();
   int status=compiler.run(null,e,e,a.toArray(new String[0]));
   System.err.println(dest+" "+status);
   if(status!=0){String s=e.toString();System.err.println(s.substring(0,Math.min(850,s.length())));}
   return status==0;
 }
 public static void main(String[] args)throws Exception{
   jars=String.join(":",Files.list(Path.of("lib")).map(Path::toString).sorted().toArray(String[]::new));
   for(String t:Files.readAllLines(Path.of("tasks"))){
    try{
     String root="out/"+t+"/", fix=root+"fix";src=t+"/prod:"+t+"/tests";
     for(String l:Files.readAllLines(Path.of(t,"plan"))){
      String[] f=l.split(" ");
      if(!build(root+f[0],f[0].startsWith("gen")?root+"bug:"+fix:fix,Arrays.asList(f).subList(1,f.length),!f[0].startsWith("gen"))){
       if(f[0].equals("fix"))break;
      }else Files.writeString(Path.of(root+f[0],"OK"),"ok");
     }
     Files.copy(Path.of(t,"suite"),Path.of(root+"suite"));
    }catch(Throwable e){System.err.println("BROKEN "+t+" "+e);}
   }
 }
}
