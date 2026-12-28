package dev.iron.sliders;

import android.view.*;
import android.widget.*;
import android.util.Log;
import java.lang.reflect.*;
import de.robv.android.xposed.*;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

public final class Hook implements IXposedHookLoadPackage {
 private static final String TAG="IronSliders";
 private static final String ROW="iron.qs.bottom.13";
 private static SeekBar seek(View v){
  if(v instanceof SeekBar)return (SeekBar)v;
  if(v instanceof ViewGroup){
   ViewGroup group=(ViewGroup)v;
   for(int i=0;i<group.getChildCount();i++){
    SeekBar found=seek(group.getChildAt(i));if(found!=null)return found;
   }
  }
  return null;
 }
 private static boolean named(View v,String name){
  if(v.getId()==View.NO_ID)return false;
  try{return name.equals(v.getResources().getResourceEntryName(v.getId()));}
  catch(RuntimeException ignored){return false;}
 }
 private static View brightness(LinearLayout q){
  for(int i=0;i<q.getChildCount();i++){
   View child=q.getChildAt(i);
   if(named(child,"brightness_slider") || child.getClass().getName().contains("BrightnessSliderView"))return child;
  }
  return null;
 }
 private static final class Watch implements View.OnLayoutChangeListener,Runnable {
  final LinearLayout q;
  final Class<?> type;
  View hint,bright;
  LinearLayout row;
  SeekBar slider;
  Controls.Media volume;
  boolean posted,missing,failed;
  Watch(LinearLayout panel,Class<?> cls){q=panel;type=cls;}
  void schedule(){
   if(!failed && !posted){posted=true;q.post(this);}
  }
  public void onLayoutChange(View v,int a,int b,int c,int d,int e,int f,int g,int h){schedule();}
  void sync(){
   if(row==null||bright==null)return;
   if(row.getVisibility()!=bright.getVisibility())row.setVisibility(bright.getVisibility());
   if(row.getAlpha()!=bright.getAlpha())row.setAlpha(bright.getAlpha());
   int width=row.getWidth()-slider.getWidth()-Controls.dp(q.getContext(),8);
   View note=row.getChildAt(1);
   if(slider.getWidth()>0 && width>=Controls.dp(q.getContext(),24) && width<row.getWidth()/2 && note.getLayoutParams().width!=width){
    ViewGroup.LayoutParams lp=note.getLayoutParams();lp.width=width;note.setLayoutParams(lp);
   }
  }
  public void run(){
   posted=false;
   if(failed||!q.isAttachedToWindow())return;
   try{
    View target=hint!=null&&hint.getParent()==q?hint:brightness(q);
    SeekBar bar=target==null?null:seek(target);
    if(bar==null){
     if(!missing){Log.i(TAG,"Expanded QS found, waiting for brightness row");missing=true;}
     return;
    }
    if(target!=bright||row==null||row.getParent()!=q){
     if(row!=null && row.getParent()==q)q.removeView(row);
     volume=new Controls.Media(q.getContext());
     row=Controls.row(q.getContext(),volume,"♪",Controls.dp(q.getContext(),48));
     row.setTag(ROW);
     boolean first=bright==null;
     bright=target; slider=bar;
     LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,Controls.dp(q.getContext(),48));
     lp.bottomMargin=Controls.dp(q.getContext(),10);
     row.setVisibility(bright.getVisibility());
     q.addView(row,lp);
     if(first && q.indexOfChild(bright)==0){
      try{
       Field start=type.getDeclaredField("mMovableContentStartIndex");start.setAccessible(true);
       int i=start.getInt(q);if(i>0 && i<q.getChildCount())start.setInt(q,i-1);
      }catch(Throwable ignored){Log.i(TAG,"Using layout fallback for tile order");}
     }
     Controls.style(slider);
     Log.i(TAG,"Inline pair attached to "+q.getClass().getSimpleName());
    }
    int n=q.getChildCount();
    if(q.indexOfChild(bright)!=n-2||q.indexOfChild(row)!=n-1){
     q.bringChildToFront(bright);q.bringChildToFront(row);q.requestLayout();
    }
    sync();
   }catch(Throwable t){failed=true;Log.e(TAG,"Panel update skipped",t);}
  }
 }
 private static final java.util.WeakHashMap<View,java.lang.ref.WeakReference<Watch>> observers=new java.util.WeakHashMap<>();
 private static void observe(Object obj,Class<?> type,View hint){
  if(!(obj instanceof LinearLayout))return;
  LinearLayout q=(LinearLayout)obj;
  if(q.getClass().getName().contains("QuickQSPanel") || named(q,"quick_qs_panel"))return;
  java.lang.ref.WeakReference<Watch> ref=observers.get(q);
  Watch w=ref==null?null:ref.get();
  if(w==null){
   w=new Watch(q,type);observers.put(q,new java.lang.ref.WeakReference<>(w));
   q.addOnLayoutChangeListener(w);
   final Watch watcher=w;
   ViewTreeObserver.OnPreDrawListener sync=()->{
    try{if(!watcher.failed)watcher.sync();}catch(Throwable e){watcher.failed=true;Log.e(TAG,"Sync stopped",e);}
    return true;
   };
   q.addOnAttachStateChangeListener(new View.OnAttachStateChangeListener(){
    public void onViewAttachedToWindow(View v){v.getViewTreeObserver().addOnPreDrawListener(sync);watcher.schedule();}
    public void onViewDetachedFromWindow(View v){if(v.getViewTreeObserver().isAlive())v.getViewTreeObserver().removeOnPreDrawListener(sync);}
   });
   if(q.isAttachedToWindow())q.getViewTreeObserver().addOnPreDrawListener(sync);
  }
  if(hint!=null)w.hint=hint;
  w.schedule();
 }
 public void handleLoadPackage(XC_LoadPackage.LoadPackageParam p){
  if(!"com.android.systemui".equals(p.packageName)||android.os.Build.VERSION.SDK_INT!=33)return;
  Log.i(TAG,"v1.3 loaded in System UI");
  try{
   Class<?> qs=Class.forName("com.android.systemui.qs.QSPanel",false,p.classLoader);
   XC_MethodHook cb=new XC_MethodHook(){
    protected void afterHookedMethod(MethodHookParam h){
     if(h.hasThrowable())return;
     try{
      View v=h.args!=null && h.args.length==1 && h.args[0] instanceof View?(View)h.args[0]:null;
      observe(h.thisObject,qs,v);
     }catch(Throwable t){Log.e(TAG,"Cannot observe panel",t);}
    }
   };
   for(Constructor<?> ctor:qs.getDeclaredConstructors()){
    try{XposedBridge.hookMethod(ctor,cb);}catch(Throwable t){Log.w(TAG,"Constructor hook unavailable",t);}
   }
   try{XposedBridge.hookMethod(qs.getDeclaredMethod("setBrightnessView",View.class),cb);}
   catch(Throwable t){Log.i(TAG,"Using layout discovery");}
  }catch(Throwable t){Log.e(TAG,"QSPanel unavailable",t);}
 }
}
