import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.Method;
import java.util.concurrent.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;
import jdk.internal.org.objectweb.asm.tree.analysis.*;
public class Amp implements Opcodes {
 static PrintStream out=System.out;
 static class State {
  int mode,steps;StringBuilder obs=new StringBuilder();boolean changed,hit;
  State(int m){mode=m;}
 }
 static ThreadLocal<State> current=new ThreadLocal<>();
 public static class LoopLimit extends Error{}
 public static void step(){State s=current.get();if(s!=null&&++s.steps>150000)throw new LoopLimit();}
 public static void hit(){State s=current.get();if(s!=null)s.hit=true;}
 public static int number(int x){
  State s=current.get();int m=s.mode; long v=x;
  if(m>=1&&m<=9)v*=1L<<m;
  if(m==10)v+=1;if(m==11)v-=1;if(m==12)v=0;if(m==13)v=-v;if(m==14)v=1;
  if(Math.abs(v)>600000)return x;
  s.changed|=v!=x;return (int)v;
 }
 public static String text(String x){
  State s=current.get();if(x.length()>1024)return x;
  String v=switch(s.mode){
   case 15->x+x; case 16->" "+x+" ";case 17->x.toUpperCase(Locale.ROOT);
   case 18->x.toLowerCase(Locale.ROOT);case 19->"";case 20->x.isEmpty()?"x":x.substring(0,x.length()-1);
   case 21->x+"\n";case 22->x+"0";case 23->x+",";case 24->"x"+x;
   default->x;
  };s.changed|=!x.equals(v);return v;
 }
 public static void val(Object v,String key){
  State s=current.get();if(s.obs.length()>3000)return;
  String q=null;
  if(v==null)q="N";
  else if(v instanceof Boolean)q="B"+v;
  else if(v instanceof Character c)q="C"+(int)c;
  else if(v instanceof String t&&!t.matches("(?s).*@[0-9A-Fa-f]{5,}.*")&&t.length()<4096)
   q="S"+Base64.getEncoder().encodeToString(t.getBytes(java.nio.charset.StandardCharsets.UTF_8));
  else if(v instanceof Integer||v instanceof Short||v instanceof Long||v instanceof Byte)q="I"+v;
  else if(v instanceof Double||v instanceof Float)q="F"+v;
  else if(v instanceof Enum e)q="E"+e.name();
  else if(v.getClass().isArray()&&v.getClass().getComponentType().isPrimitive()&&java.lang.reflect.Array.getLength(v)<1025)
   q="A"+Base64.getEncoder().encodeToString(Arrays.deepToString(new Object[]{v}).getBytes(java.nio.charset.StandardCharsets.UTF_8));
  if(q!=null)s.obs.append(key+"="+q+";");
 }
 static boolean project(String n){return n.startsWith("org/apache/commons/")||n.startsWith("org/jsoup/")||n.startsWith("com/google/gson/")||n.startsWith("com/fasterxml/jackson/");}
 static class Loader extends URLClassLoader {
  String test,target;
  Set<String> allow=new TreeSet<>();Map<String,String> sites=new HashMap<>();
  Loader(URL[] u,String test,String target){super(u);this.test=test;this.target=target;}
  protected Class<?> findClass(String name)throws ClassNotFoundException{
   boolean guard=name.endsWith(".HelpFormatter")||name.endsWith(".UTF8JsonGenerator");
   if(!guard&&!name.equals(test)&&!name.equals(target))return super.findClass(name);
   try(InputStream stream=findResource(name.replace('.','/')+".class").openStream()){
    ClassNode c=new ClassNode();new ClassReader(stream.readAllBytes()).accept(c,0);
    for(MethodNode m:c.methods){
     if(guard){
      Set<LabelNode> seen=new HashSet<>();
      for(var n:m.instructions.toArray()){
       if(n instanceof LabelNode label)seen.add(label);
       if(n instanceof JumpInsnNode jump && seen.contains(jump.label))
        m.instructions.insertBefore(n,new MethodInsnNode(INVOKESTATIC,"Amp","step","()V",false));
      }
     }
     if(name.equals(target)){
      if(m.instructions.size()>0)m.instructions.insert(new MethodInsnNode(INVOKESTATIC,"Amp","hit","()V",false));
     }else if(name.equals(test)&&m.name.startsWith("test")&&m.desc.equals("()V"))transform(c,m);
    }
    ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);byte[] b=w.toByteArray();
    return defineClass(name,b,0,b.length);
   }catch(Exception e){throw new ClassNotFoundException(name,e);}
  }
  void transform(ClassNode c,MethodNode method)throws Exception{
   AbstractInsnNode[] ins=method.instructions.toArray();
   for(var n:ins)if(n instanceof MethodInsnNode a && (a.owner.contains("mockito")||a.owner.contains("/mock/")||a.owner.contains("Piped")||a.owner.contains("Thread")||a.owner.contains("Socket")||a.owner.contains("Process")||a.owner.contains("java/io/File")||a.owner.startsWith("java/net/")||a.name.equals("exit")||a.name.equals("wait")||a.name.equals("sample")))return;
   var frames=new Analyzer<SourceValue>(new SourceInterpreter()).analyze(c.name,method);
   Map<AbstractInsnNode,String> inputs=new LinkedHashMap<>();
   int pos=0;
   for(int i=0;i<ins.length;i++){
    if(!(ins[i] instanceof MethodInsnNode a)||frames[i]==null)continue;
    Type[] args=Type.getArgumentTypes(a.desc);
    if(a.getOpcode()==INVOKESTATIC&&(a.owner.startsWith("org/junit/")||a.owner.startsWith("org/evosuite/"))&&(a.name.startsWith("assert")||a.name.startsWith("assume")||a.name.equals("verifyException")||a.name.equals("fail"))&&a.desc.endsWith("V")){
     for(int j=args.length-1;j>=0;j--)method.instructions.insertBefore(a,new InsnNode(args[j].getSize()==2?POP2:POP));
     method.instructions.remove(a);continue;
    }
    if(!project(a.owner)&&!a.owner.matches("java/(io/(String(Reader|Writer)|ByteArrayOutputStream)|lang/String(Builder|Buffer)?)"))continue;
    for(int j=0;j<args.length;j++){
     var src=frames[i].getStack(frames[i].getStackSize()-args.length+j);
     if(src.insns.size()!=1)continue;
     var b=src.insns.iterator().next();int op=b.getOpcode();
     if(args[j].getSort()==Type.INT&&((op>=ICONST_M1&&op<=SIPUSH&&!(op>=LCONST_0&&op<=DCONST_1))||(b instanceof LdcInsnNode z&&z.cst instanceof Integer)))inputs.put(b,"I");
     if(args[j].getDescriptor().equals("Ljava/lang/String;")&&b instanceof LdcInsnNode z&&z.cst instanceof String)inputs.put(b,"S");
    }
    Type v=Type.getReturnType(a.desc);
    if(v.getSort()==Type.VOID||a.name.equals("hashCode")||a.name.equals("identityHashCode"))continue;
    InsnList s=new InsnList();s.add(new InsnNode(v.getSize()==2?DUP2:DUP));
    if(v.getSort()<=Type.DOUBLE){
     String owner="java/lang/"+new String[]{"","Boolean","Character","Byte","Short","Integer","Float","Long","Double"}[v.getSort()];
     s.add(new MethodInsnNode(INVOKESTATIC,owner,"valueOf","("+v.getDescriptor()+")L"+owner+";",false));
    }
    s.add(new LdcInsnNode((pos++)+"."+a.name));
    s.add(new MethodInsnNode(INVOKESTATIC,"Amp","val","(Ljava/lang/Object;Ljava/lang/String;)V",false));
    method.instructions.insert(a,s);
   }
   String desc="";
   for(var ent:inputs.entrySet()){
    boolean num=ent.getValue().equals("I");
    var b=ent.getKey();desc+=num?"i"+(b instanceof IntInsnNode w?w.operand:b instanceof LdcInsnNode w?w.cst:b.getOpcode()-ICONST_0)+"_":"s_";
    method.instructions.insert(b,new MethodInsnNode(INVOKESTATIC,"Amp",num?"number":"text",num?"(I)I":"(Ljava/lang/String;)Ljava/lang/String;",false));
   }
   allow.add(method.name);sites.put(method.name,desc);
  }
 }
 static URL path(String w)throws Exception{return Path.of(w).toUri().toURL();}
 static String execute(Method f,int mode){
  State s=new State(mode);current.set(s);String status="ok";
  try{f.invoke(f.getDeclaringClass().getDeclaredConstructor().newInstance());}
  catch(Throwable e){Throwable t=e instanceof java.lang.reflect.InvocationTargetException?e.getCause():e;
   status=(t instanceof Exception?"ex":"err")+t.getClass().getName();}
  return (s.changed?"1":"0")+(s.hit?"1":"0")+"\t"+status+"\t"+s.obs;
 }
 public static void main(String[] a)throws Exception{
  System.setOut(new PrintStream(OutputStream.nullOutputStream()));
  String task=a[0],root="out/"+task+"/";boolean reverse=a[1].equals("1");
  Set<String> excluded=new HashSet<>(Files.readAllLines(Path.of("exclude")));
  var worker=Executors.newSingleThreadExecutor(r->{Thread t=new Thread(r);t.setDaemon(true);return t;});
  Map<String,List<Integer>> plan=new TreeMap<>();
  if(Files.exists(Path.of(root+"bank")))for(String l:Files.readAllLines(Path.of(root+"bank"))){
   String[] z=l.split(" ");plan.computeIfAbsent(z[0],k->new ArrayList<>()).add(Integer.parseInt(z[1]));
  }
  for(String arm:a[2].split(",")){
   String target=null;
   if(Files.exists(Path.of(root+arm+".class"))){
    byte[] b=Files.readAllBytes(Path.of(root+arm+".class"));String n=new ClassReader(b).getClassName();
    target=n.replace('/','.');Path p=Path.of(root+arm+"/"+n+".class");Files.createDirectories(p.getParent());Files.write(p,b);
   }
   for(String line:Files.readAllLines(Path.of(root+"suite"))){
    String[] z=line.split(" ");if(!z[0].startsWith("gen")||!Files.exists(Path.of(root+z[0]+"/OK")))continue;
    try(Loader l=new Loader(new URL[]{path(root+arm),path(root+(arm.equals("fix")||!Files.exists(Path.of(root+arm+".class"))?"fix":"bug")),path(root+"fix"),path(root+z[0])},z[1],target)){
     Class<?> cl=Class.forName(z[1],false,l);
     var methods=new ArrayList<>(l.allow);if(reverse)Collections.reverse(methods);
     for(String name:methods){
      String id=z[0]+"."+name;String sites=l.sites.get(name);if(excluded.contains(task+" "+id))continue;
      if(!plan.isEmpty()&&!plan.containsKey(id))continue;
      List<Integer> modes=new ArrayList<>();
      if(!plan.isEmpty())modes.addAll(plan.get(id));
      else for(int j=0;j<=24;j++)if(j==0||(j<=14&&sites.contains("i"))||(j>=15&&sites.contains("s")))modes.add(j);
      if(reverse)Collections.reverse(modes);
      Method f=cl.getMethod(name);
      for(int m:modes){
       if(z[1].contains("HelpFormatter")&&m>=10&&m<=14)continue;
       var future=worker.submit(()->execute(f,m));
       try{
        String x=future.get(1550,TimeUnit.MILLISECONDS);
        if(m==0||x.startsWith("1"))out.println("R\t"+task+"\t"+arm+"\t"+id+"\t"+m+"\t"+sites+"\t"+x);
       }catch(TimeoutException e){out.println("TIME\t"+task+"\t"+arm+"\t"+id+"\t"+m);Runtime.getRuntime().halt(9);}
      }
     }
    }catch(Throwable e){out.println("BAD\t"+task+"\t"+arm+"\t"+z[1]+"\t"+e);}
   }
  }
  Runtime.getRuntime().halt(0);
 }
}
