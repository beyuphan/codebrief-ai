import * as vscode from 'vscode';
import { CodeBriefSidebarProvider } from './sidebar_view';

export function activate(context: vscode.ExtensionContext) {
    console.log('CodeBrief AI eklentisi aktif edildi.');

    // Sidebar WebView Provider'ı kaydet
    const provider = new CodeBriefSidebarProvider(context.extensionUri);

    context.subscriptions.push(
        vscode.window.registerWebviewViewProvider(
            CodeBriefSidebarProvider.viewType,
            provider,
            {
                // Sidebar arka planda çalışmaya devam etsin
                webviewOptions: { retainContextWhenHidden: true }
            }
        )
    );

    // Komut: Sidebar'ı aç
    context.subscriptions.push(
        vscode.commands.registerCommand('codebrief.generateReport', () => {
            vscode.commands.executeCommand('workbench.view.extension.codebrief-sidebar');
        })
    );
}

export function deactivate() {
    console.log('CodeBrief AI eklentisi devre dışı bırakıldı.');
}
