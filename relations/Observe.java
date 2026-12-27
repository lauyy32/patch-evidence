import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.Method;
import java.util.concurrent.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
import jdk.internal.org.objectweb.asm.tree.analysis.*;

/** Only change direct producer arguments. JUnit assertion operands are never rewritten. */
public class Observe implements Opcodes {
 static PrintStream out=System.out;
 static class State {
  int mode; boolean changed; List<String> checks=new ArrayList<>();
  TreeSet<String> visited=new TreeSet<>(); TreeMap<String,String> obs=new TreeMap<>();
 }
 static ThreadLocal<State> local=new ThreadLocal<>();
 public static void enter(String id){State s=local.get(); if(s!=null && s.visited.size()<200)s.visited.add(id);}
 public static void assertion(String id){State s=local.get();if(s!=null && s.checks.size()<120)s.checks.add(id);}
 public static int num(int x){
  State s=local.get();if(s==null||Math.abs((long)x)>8192)return x;
  int y=switch(s.mode){case 7->x+1;case 8->0;case 9->x*2;case 10->x-1;case 11->Math.max(-16000,Math.min(16000,x*64));default->x;};
  s.changed|=y!=x;return y;
 }
 public static String rewrite(String x){
  State s=local.get();if(s==null||x.length()>2048)return x;
  String y=switch(s.mode){case 1->" "+x+" ";case 2->x.toUpperCase(Locale.ROOT);case 3->x.toLowerCase(Locale.ROOT);
   case 4->x+"0";case 5->"";case 6->x+x;case 12->x.replace(":", " : ").replace(",", ", ");case 13->x+"\n";case 14->x.isEmpty()?"x":x.substring(0,x.length()-1);default->x;};
  s.changed|=!y.equals(x);return y;
 }
 public static void val(Object v,String key){
  State s=local.get(); if(s==null||s.obs.size()>80)return;
  String q=null;
  if(v==null)q="N";
  else if(v instanceof Boolean || v instanceof Character)q="B"+(int)(v instanceof Character?(Character)v:(Boolean)v?1:0);
  else if(v instanceof Integer||v instanceof Short||v instanceof Long||v instanceof Byte)q="I"+v;
  else if(v instanceof Double||v instanceof Float)q="F"+v;
  else if(v instanceof String x && x.length()<1024 && !x.matches("(?s).*@[0-9a-fA-F]{5,}.*"))
   q="S"+Base64.getEncoder().encodeToString(x.getBytes(java.nio.charset.StandardCharsets.UTF_8));
  if(q!=null)s.obs.put(key,q);
 }
 static boolean project(String n){return n.startsWith("org/apache/commons/jxpath/")||n.startsWith("com/fasterxml/jackson/");}
 static MethodInsnNode call(String name,String desc){return new MethodInsnNode(INVOKESTATIC,"Observe",name,desc,false);}
 static InsnList hook(String op,String id){
  InsnList a=new InsnList(); a.add(new LdcInsnNode(id));a.add(call(op,"(Ljava/lang/String;)V"));return a;
 }
 static Set<String> targets;
 static class Loader extends URLClassLoader {
  String test;Map<String,String> sizes=new HashMap<>();
  Loader(URL[] u,String name){super(u);test=name;}
  protected Class<?> findClass(String name)throws ClassNotFoundException{
   if(!name.equals(test)&&!targets.contains(name))return super.findClass(name);
   try(InputStream s=findResource(name.replace('.','/')+".class").openStream()){
    ClassNode c=new ClassNode();new ClassReader(s).accept(c,0);
    for(MethodNode m:c.methods)if(m.instructions.size()>0){
     if(name.equals(test)){
      if(m.desc.equals("()V")&&m.name.startsWith("test"))weave(c,m);
     }else m.instructions.insert(hook("enter",name+"."+m.name+":"+Integer.toHexString(m.desc.hashCode())));
    }
    ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);byte[] data=w.toByteArray();
    return defineClass(name,data,0,data.length);
   }catch(Throwable e){throw new ClassNotFoundException(name,e);}
  }
  void weave(ClassNode c,MethodNode m)throws Exception{
   var ins=m.instructions.toArray();var frames=new Analyzer<SourceValue>(new SourceInterpreter()).analyze(c.name,m);
   Set<AbstractInsnNode> producers=new HashSet<>();String shape="";int pos=0;
   for(int i=0;i<ins.length;i++){
    if(!(ins[i] instanceof MethodInsnNode a)||frames[i]==null)continue;
    if(a.name.startsWith("assert")||a.name.equals("fail")||a.name.equals("verifyException")){
     m.instructions.insertBefore(a,hook("assertion",i+"."+a.name));continue;
    }
    if(!project(a.owner)&&!a.owner.equals("java/io/StringReader"))continue;
    Type[] args=Type.getArgumentTypes(a.desc);
    for(int j=0;j<args.length;j++){
     var src=frames[i].getStack(frames[i].getStackSize()-args.length+j);
     if(src.insns.size()!=1)continue;
     var b=src.insns.iterator().next();int op=b.getOpcode();
     boolean num=args[j].getSort()==Type.INT&&((op>=ICONST_M1&&op<=ICONST_5)||op==BIPUSH||op==SIPUSH||(b instanceof LdcInsnNode z&&z.cst instanceof Integer));
     boolean str=args[j].getDescriptor().equals("Ljava/lang/String;")&&b instanceof LdcInsnNode z&&z.cst instanceof String;
     if((num||str)&&producers.add(b)){
      m.instructions.insert(b,num?call("num","(I)I"):call("rewrite","(Ljava/lang/String;)Ljava/lang/String;"));shape+=num?"i":"s";
     }
    }
    Type v=Type.getReturnType(a.desc);
    if(v.getSort()==Type.VOID||a.name.equals("hashCode")||a.name.equals("identityHashCode"))continue;
    InsnList s=new InsnList();s.add(new InsnNode(v.getSize()==2?DUP2:DUP));
    if(v.getSort()<=Type.DOUBLE){
     String owner="java/lang/"+new String[]{"","Boolean","Character","Byte","Short","Integer","Float","Long","Double"}[v.getSort()];
     s.add(new MethodInsnNode(INVOKESTATIC,owner,"valueOf","("+v.getDescriptor()+")L"+owner+";",false));
    }
    s.add(new LdcInsnNode((pos++)+"."+a.name));s.add(call("val","(Ljava/lang/Object;Ljava/lang/String;)V"));m.instructions.insert(a,s);
   }
   sizes.put(m.name,shape);
  }
 }
 static URL path(String p)throws Exception{return Path.of(p).toUri().toURL();}
 static String execute(Method f,int mode){
  State s=new State();local.set(s);s.mode=mode;String status="ok";
  try{
   Object test;
   if(f.getDeclaringClass().getName().startsWith("org.apache.commons.jxpath.")){
    Thread.currentThread().setContextClassLoader(f.getDeclaringClass().getClassLoader());
    try{test=f.getDeclaringClass().getDeclaredConstructor().newInstance();}
    catch(NoSuchMethodException e){test=f.getDeclaringClass().getDeclaredConstructor(String.class).newInstance(f.getName());}
   }else test=f.getDeclaringClass().getDeclaredConstructor().newInstance();
   if(test instanceof junit.framework.TestCase x){x.setName(f.getName());x.runBare();}
   else f.invoke(test);
  }catch(Throwable e){
   Throwable t=e instanceof java.lang.reflect.InvocationTargetException?e.getCause():e;
   status=t instanceof AssertionError?"assert":(t instanceof Exception?"ex":"err")+t.getClass().getName();
  }
  StringBuilder o=new StringBuilder();
  s.obs.forEach((k,v)->o.append(k).append("=").append(v).append(";"));
  return (s.changed?"1":"0")+"\t"+status+"\t"+String.join(",",s.checks)+"\t"+String.join(",",s.visited)+"\t"+o;
 }
 public static void main(String[] args)throws Exception{
  System.setOut(new PrintStream(OutputStream.nullOutputStream()));
  String root="out/"+args[0]+"/";boolean rev=args[1].equals("1");
  targets=new TreeSet<>(Files.readAllLines(Path.of("targets")));
  var worker=Executors.newSingleThreadExecutor(r->{Thread t=new Thread(r);t.setDaemon(true);return t;});
  Set<String> blocked=new HashSet<>(Files.readAllLines(Path.of("blocked")));
  Map<String,List<Integer>> bank=new TreeMap<>();
  if(Files.exists(Path.of("bank")))for(String l:Files.readAllLines(Path.of("bank"))){
   var z=l.split(" ");bank.computeIfAbsent(z[0],k->new ArrayList<>()).add(Integer.valueOf(z[1]));
  }
  for(String arm:args[2].split(",")){
   String target="";
   if(Files.exists(Path.of(arm+".class"))){
    byte[] b=Files.readAllBytes(Path.of(arm+".class"));String n=new ClassReader(b).getClassName();
    target=n.replace('/','.');Path p=Path.of(root+arm+"/"+n+".class");Files.createDirectories(p.getParent());Files.write(p,b);
    out.println("TARGET "+arm+" "+target);targets.add(target);
   }
   for(String line:Files.readAllLines(Path.of(root+"suite"))){
    if(line.isBlank())continue;
    String[] z=line.split(" ");String id=z[0]+"."+z[1]+".";
    if(!z[0].equals("dev")&&!Files.exists(Path.of(root+z[0]+"/OK")))continue;
    if(!bank.isEmpty()&&bank.keySet().stream().noneMatch(k->k.startsWith(id)))continue;
    try(Loader l=new Loader(new URL[]{path(root+arm),path(root+(arm.equals("fix")?"fix":"bug")),path(root+"fix"),path(root+z[0])},z[1])){
     Class<?> cl=Class.forName(z[1],false,l);
     var methods=new ArrayList<>(l.sizes.keySet());Collections.sort(methods);if(rev)Collections.reverse(methods);
     for(String name:methods){
      String k=id+name;if(blocked.contains(k)||(!bank.isEmpty()&&!bank.containsKey(k)))continue;
      Method f;try{f=cl.getMethod(name);}catch(NoSuchMethodException e){continue;}
      var modes=new ArrayList<Integer>();String shape=l.sizes.get(name);
      if(!bank.isEmpty())modes.addAll(bank.get(k));else for(int m=0;m<=14;m++)if(m==0||shape.contains(m>=7&&m<=11?"i":"s"))modes.add(m);
      if(rev)Collections.reverse(modes);
      for(int m:modes){
       var future=worker.submit(()->execute(f,m));
       try{String result=future.get(2200,TimeUnit.MILLISECONDS);
        if(m==0||result.startsWith("1"))out.println("R\t"+arm+"\t"+k+"\t"+m+"\t"+result);
       }catch(TimeoutException e){out.println("TIME "+arm+" "+k+" "+m);Runtime.getRuntime().halt(9);}
      }
     }
    }catch(Throwable e){out.println("BAD "+arm+" "+id+" "+e);}
   }
  }
  Runtime.getRuntime().halt(0);
 }
}
