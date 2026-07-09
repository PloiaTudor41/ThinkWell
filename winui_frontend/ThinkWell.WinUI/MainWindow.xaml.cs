using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Navigation;

namespace ThinkWell.WinUI;

public sealed partial class MainWindow : Window
{
    public MainWindow()
    {
        this.InitializeComponent();
        NavView.SelectionChanged += OnSelectionChanged;
        // Default page
        NavView.SelectedItem = NavView.MenuItems[0];
        NavigateTo("Dashboard");
    }

    private void OnSelectionChanged(NavigationView sender, NavigationViewSelectionChangedEventArgs args)
    {
        if (args.SelectedItem is NavigationViewItem selectedItem && selectedItem.Tag is string tag)
        {
            NavigateTo(tag);
        }
    }

    private void NavigateTo(string pageKey)
    {
        // Simple mapping – each page will be a UserControl in Views folder.
        Type pageType = pageKey switch
        {
            "Dashboard" => typeof(Views.DashboardPage),
            "Chat" => typeof(Views.ChatPage),
            "Tasks" => typeof(Views.TasksPage),
            "Pomodoro" => typeof(Views.PomodoroPage),
            "Settings" => typeof(Views.SettingsPage),
            _ => typeof(Views.DashboardPage),
        };
        ContentFrame.Navigate(pageType);
    }
}
