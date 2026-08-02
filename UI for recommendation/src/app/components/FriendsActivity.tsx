import { Users, Gamepad2, Clock, Cpu } from "lucide-react";

interface Activity {
  id: number;
  username: string;
  avatar: string;
  game: string;
  action: string;
  time: string;
  status: "online" | "playing" | "offline";
}

const friendsActivity: Activity[] = [
  {
    id: 1,
    username: "ShadowHunter92",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=1",
    game: "Dark Realms",
    action: "Playing",
    time: "2h 30m",
    status: "playing",
  },
  {
    id: 2,
    username: "NeonRider",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=2",
    game: "Velocity Racer X",
    action: "Playing",
    time: "45m",
    status: "playing",
  },
  {
    id: 3,
    username: "CosmicExplorer",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=3",
    game: "Cosmic Frontier",
    action: "Unlocked achievement",
    time: "1h ago",
    status: "online",
  },
  {
    id: 4,
    username: "PixelWarrior",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=4",
    game: "Battle Arena",
    action: "Online",
    time: "Just now",
    status: "online",
  },
  {
    id: 5,
    username: "GamerPro88",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=5",
    game: "FPS Elite",
    action: "Playing",
    time: "3h 15m",
    status: "playing",
  },
  {
    id: 6,
    username: "StealthNinja",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=6",
    game: "Stealth Ops",
    action: "Saved recommendation",
    time: "30m ago",
    status: "online",
  },
];

export function FriendsActivity() {
  const onlineCount = friendsActivity.filter((a) => a.status !== "offline").length;

  return (
    <div className="bg-[#16181f] rounded p-4 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="flex items-center gap-2">
          <Users className="w-5 h-5" />
          Friends Activity
        </h3>
        <span className="text-xs text-gray-400">{onlineCount} online</span>
      </div>

      <div className="space-y-3 overflow-y-auto max-h-[calc(100vh-260px)]">
        {friendsActivity.map((activity) => (
          <div
            key={activity.id}
            className="flex gap-3 p-2 hover:bg-[#1a1d29] rounded transition-colors cursor-pointer"
          >
            <div className="relative flex-shrink-0">
              <img src={activity.avatar} alt={activity.username} className="w-10 h-10 rounded-full bg-gray-700" />
              <div
                className={`absolute bottom-0 right-0 w-3 h-3 rounded-full border-2 border-[#16181f] ${
                  activity.status === "playing" ? "bg-green-500" :
                  activity.status === "online" ? "bg-blue-500" : "bg-gray-500"
                }`}
              />
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-sm truncate">{activity.username}</div>
              <div className="text-xs text-gray-400 truncate">{activity.game}</div>
              <div className="flex items-center gap-1 text-xs text-gray-500 mt-1">
                {activity.status === "playing" ? (
                  <><Gamepad2 className="w-3 h-3" /><span>{activity.action}</span></>
                ) : activity.action === "Saved recommendation" ? (
                  <><Cpu className="w-3 h-3" /><span>{activity.action}</span></>
                ) : (
                  <><Clock className="w-3 h-3" /><span>{activity.action}</span></>
                )}
              </div>
            </div>
            <div className="text-xs text-gray-500 flex-shrink-0">{activity.time}</div>
          </div>
        ))}
      </div>

      <div className="mt-4 pt-4 border-t border-[#2a2d3a]">
        <div className="text-xs text-gray-500 flex items-center gap-1.5">
          <Cpu className="w-3.5 h-3.5 text-blue-500" />
          Similar players improve your recommendations
        </div>
      </div>
    </div>
  );
}
