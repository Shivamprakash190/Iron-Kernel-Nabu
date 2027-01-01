package com.iron.connect;
import android.app.Activity;
import android.app.ActivityOptions;
import android.content.Intent;
import android.content.pm.ResolveInfo;
import android.os.Bundle;
import android.view.Display;
import android.widget.*;
import java.util.*;

public class WorkspaceActivity extends Activity {
    @Override protected void onCreate(Bundle b){super.onCreate(b);show(this);}
    static void show(Activity a){
        LinearLayout root=new LinearLayout(a);root.setOrientation(1);root.setPadding(28,28,28,28);
        TextView heading=new TextView(a);heading.setText("Iron Workspace");heading.setTextSize(28);root.addView(heading);
        int display=android.os.Build.VERSION.SDK_INT>=30?a.getDisplay().getDisplayId():a.getWindowManager().getDefaultDisplay().getDisplayId();
        TextView msg=new TextView(a);msg.setText(display==Display.DEFAULT_DISPLAY?"Main tablet display — use the laptop's independent workspace to launch apps separately.":"Independent Android display "+display+" · Select an app");root.addView(msg);
        EditText search=new EditText(a);search.setSingleLine(true);search.setHint("Search applications");root.addView(search);
        ListView list=new ListView(a);root.addView(list,new LinearLayout.LayoutParams(-1,0,1));a.setContentView(root);
        Intent launcher=new Intent(Intent.ACTION_MAIN);launcher.addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> all=a.getPackageManager().queryIntentActivities(launcher,0);
        Collections.sort(all,(x,y)->x.loadLabel(a.getPackageManager()).toString().compareToIgnoreCase(y.loadLabel(a.getPackageManager()).toString()));
        ArrayList<ResolveInfo> selected=new ArrayList<>();
        ArrayList<String> names=new ArrayList<>();
        ArrayAdapter<String> adapter=new ArrayAdapter<>(a,android.R.layout.simple_list_item_1,names);
        list.setAdapter(adapter);
        Runnable filter=()->{String q=search.getText().toString().toLowerCase(Locale.ROOT);selected.clear();names.clear();for(ResolveInfo r:all){if(r.activityInfo.packageName.equals(a.getPackageName()))continue;String n=r.loadLabel(a.getPackageManager()).toString();if((n+" "+r.activityInfo.packageName).toLowerCase(Locale.ROOT).contains(q)){selected.add(r);names.add(n+"\n"+r.activityInfo.packageName);}}adapter.notifyDataSetChanged();};
        search.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int af){}public void onTextChanged(CharSequence s,int st,int before,int count){filter.run();}public void afterTextChanged(android.text.Editable e){}});
        filter.run();
        list.setOnItemClickListener((parent,view,pos,id)->{ResolveInfo r=selected.get(pos);Intent i=new Intent(Intent.ACTION_MAIN);i.addCategory(Intent.CATEGORY_LAUNCHER);i.setClassName(r.activityInfo.packageName,r.activityInfo.name);i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_MULTIPLE_TASK);
            try{ActivityOptions opts=ActivityOptions.makeBasic();opts.setLaunchDisplayId(display);a.startActivity(i,opts.toBundle());}catch(Exception e){Toast.makeText(a,"This app cannot be launched on this display.",Toast.LENGTH_LONG).show();}
        });
    }
}
