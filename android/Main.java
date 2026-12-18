package app.campusly.mobile;

import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.widget.*;
import android.view.View;

// Use the system browser for its origin isolation, password manager, microphone and downloads.
public final class Main extends Activity {
    public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackgroundColor(Color.rgb(17,60,52));
        panel.setPadding(56,170,56,90);
        TextView title = new TextView(this);
        title.setText("Campusly");
        title.setTextColor(Color.rgb(209,250,131));
        title.setTextSize(35);
        panel.addView(title);
        TextView note = new TextView(this);
        note.setText("Open your campus workspace in your browser. Enter the HTTPS address from your administrator. Only use a server you trust.");
        note.setTextColor(Color.WHITE);
        note.setTextSize(17);
        note.setPadding(0,50,0,50);
        panel.addView(note);
        final EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setTextColor(Color.WHITE);
        input.setHintTextColor(Color.LTGRAY);
        input.setHint("https://your-campus-server");
        input.setText(getPreferences(0).getString("origin",""));
        panel.addView(input);
        Button launch = new Button(this);
        launch.setText("Open workspace");
        panel.addView(launch);
        launch.setOnClickListener(new View.OnClickListener(){
            public void onClick(View v) {
                Uri uri=Uri.parse(input.getText().toString().trim());
                if(!"https".equals(uri.getScheme()) || uri.getHost()==null || uri.getUserInfo()!=null || uri.getQuery()!=null || uri.getFragment()!=null || !(uri.getPath().isEmpty() || "/".equals(uri.getPath()))) {
                    input.setError("Enter an HTTPS origin without a path");
                    return;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW,uri));
                    getPreferences(0).edit().putString("origin",uri.toString()).apply();
                } catch(android.content.ActivityNotFoundException e) {
                    input.setError("Install a browser to continue");
                }
            }
        });
        setContentView(panel);
    }
}
