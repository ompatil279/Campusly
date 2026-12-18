import SwiftUI

@main
struct Campusly: App {
    var body: some Scene { WindowGroup { Workspace() } }
}

struct Workspace: View {
    @AppStorage("origin") private var address = ""
    @Environment(\.openURL) private var openURL
    private var origin: URL? {
        guard let u = URL(string: address), u.scheme == "https",
              u.host != nil, u.user == nil, u.password == nil,
              u.query == nil, u.fragment == nil,
              u.path == "" || u.path == "/" else { return nil }
        return u
    }
    var body: some View {
        NavigationStack {
            Form {
                Section("Campus workspace") {
                    Text("Enter the HTTPS address provided by your administrator. Only open a server you trust.")
                    TextField("https://your-campus-server", text: $address)
                        .textInputAutocapitalization(.never).autocorrectionDisabled()
                        .keyboardType(.URL)
                    Button("Open in browser") {
                        if let url = origin { openURL(url) }
                    }.disabled(origin == nil)
                }
            }.navigationTitle("Campusly")
        }
    }
}
